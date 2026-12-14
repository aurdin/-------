from zipfile import BadZipFile
from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils.translation import gettext_lazy as _

from openpyxl.utils.exceptions import InvalidFileException # type: ignore

from .export import DirectoryExportService
from .import_service import DirectoryImportService
from apps.catalog.services.codes import reset_code_sequence


class DirectoryImportForm(forms.Form):
    """Форма загрузки Excel-файла для импорта справочника."""

    file = forms.FileField(
        label=_("Excel file"),
    )


class DirectoryExportAdminMixin:
    """Добавляет универсальные импорт, экспорт и очистку справочника через actions."""

    change_list_template = "admin/common/directory/change_list.html"

    def changelist_view(self, request, extra_context=None):
        action = request.POST.get("action")
        if action in ("action_export_to_excel", "action_import_from_excel", "action_truncate_table"):
            handler = getattr(self, action)
            return handler(request, None)
        return super().changelist_view(request, extra_context)

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions["action_export_to_excel"] = (
            self.__class__.action_export_to_excel,
            "action_export_to_excel",
            _("Export"),
        )
        actions["action_import_from_excel"] = (
            self.__class__.action_import_from_excel,
            "action_import_from_excel",
            _("Import"),
        )
        actions["action_truncate_table"] = (
            self.__class__.action_truncate_table,
            "action_truncate_table",
            _("Clear table"),
        )
        return actions

    def action_export_to_excel(self, request, queryset):
        return redirect(reverse(f"admin:{self._get_export_url_name()}"))

    def action_import_from_excel(self, request, queryset):
        return redirect(reverse(f"admin:{self._get_import_url_name()}"))

    def action_truncate_table(self, request, queryset):
        return redirect(reverse(f"admin:{self._get_truncate_url_name()}"))

    def get_urls(self):
        urls = super().get_urls()

        custom_urls = [
            path(
                "export/",
                self.admin_site.admin_view(self.export_to_excel),
                name=self._get_export_url_name(),
            ),
            path(
                "import/",
                self.admin_site.admin_view(self.import_from_excel),
                name=self._get_import_url_name(),
            ),
            path(
                "truncate/",
                self.admin_site.admin_view(self.truncate_table),
                name=self._get_truncate_url_name(),
            ),
        ]

        return custom_urls + urls

    def export_to_excel(self, request):
        output = DirectoryExportService.export(
            self.model.objects.all()
        )

        filename = f"{self.model._meta.model_name}s.xlsx"

        response = HttpResponse(
            output.getvalue(),
            content_type=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
        )

        response["Content-Disposition"] = (
            f'attachment; filename="{filename}"'
        )

        return response

    def import_from_excel(self, request):
        form = DirectoryImportForm(request.POST or None, request.FILES or None)

        if request.method == "POST" and form.is_valid():
            try:
                headers, data = DirectoryImportService.read_workbook(
                    form.cleaned_data["file"]
                )

                DirectoryImportService.validate_headers(
                    self.model,
                    headers,
                )

                if not data:
                    raise ValidationError(
                        _("The Excel file contains no data rows.")
                    )

                prepared_rows = DirectoryImportService.prepare_rows(
                    self.model,
                    data,
                )

                results = DirectoryImportService.import_rows(
                    self.model,
                    prepared_rows,
                )

                created = sum(
                    result["action"] == "create"
                    for result in results
                )

                updated = sum(
                    result["action"] == "update"
                    for result in results
                )

                messages.success(
                    request,
                    _(
                        "Import completed. Created: %(created)s; "
                        "updated: %(updated)s."
                    )
                    % {
                        "created": created,
                        "updated": updated,
                    },
                )

                return redirect(
                    reverse(
                        f"admin:{self.model._meta.app_label}_"
                        f"{self.model._meta.model_name}_changelist"
                    )
                )

            except ValidationError as exc:
                form.add_error(
                    "file",
                    "; ".join(str(message) for message in exc.messages),
                )

            except (BadZipFile, InvalidFileException, OSError):
                form.add_error(
                    "file",
                    _("The uploaded file is not a valid Excel workbook."),
                )

        context = {
            **self.admin_site.each_context(request),
            "title": _("Import %(model)s from Excel")
            % {"model": self.model._meta.verbose_name},
            "opts": self.model._meta,
            "form": form,
        }

        return render(
            request,
            "admin/common/directory/import_form.html",
            context,
        )

    def truncate_table(self, request):
        if request.method == "POST":
            from django.db import connection

            table = self.model._meta.db_table
            with connection.cursor() as cursor:
                cursor.execute(
                    f'TRUNCATE TABLE "{table}" RESTART IDENTITY CASCADE'
                )

            for field in self.model._meta.concrete_fields:
                if field.name.endswith("_code"):
                    reset_code_sequence(self.model, field.name)

            messages.success(
                request,
                _("Table %(table)s has been cleared.") % {"table": table},
            )

            return redirect(
                reverse(
                    f"admin:{self.model._meta.app_label}_"
                    f"{self.model._meta.model_name}_changelist"
                )
            )

        context = {
            **self.admin_site.each_context(request),
            "title": _("Clear %(model)s table")
            % {"model": self.model._meta.verbose_name},
            "opts": self.model._meta,
            "truncate_url_name": f"admin:{self._get_truncate_url_name()}",
        }

        return render(
            request,
            "admin/common/directory/truncate_confirm.html",
            context,
        )

    def _get_export_url_name(self):
        return (
            f"{self.model._meta.app_label}_"
            f"{self.model._meta.model_name}_export"
        )

    def _get_import_url_name(self):
        return (
            f"{self.model._meta.app_label}_"
            f"{self.model._meta.model_name}_import"
        )

    def _get_truncate_url_name(self):
        return (
            f"{self.model._meta.app_label}_"
            f"{self.model._meta.model_name}_truncate"
        )