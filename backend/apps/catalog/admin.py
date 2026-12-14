"""Admin configuration for product catalog models."""

from zipfile import BadZipFile

from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TranslationAdmin  # type: ignore
from openpyxl.utils.exceptions import InvalidFileException  # type: ignore
from django.forms.models import BaseInlineFormSet
from django.contrib.admin.widgets import RelatedFieldWidgetWrapper
from apps.directory.characteristics.models import CharacteristicValue, Unit

from apps.catalog.models import (
    Product,
    ProductCharacteristic,
    ProductImage,
    ProductNameRule,
    ProductNameRuleComponent,
)
from apps.catalog.forms import ProductCharacteristicAdminForm
from apps.catalog.services.product_import import ProductImportService
from apps.directory.services.export_admin import DirectoryExportAdminMixin, DirectoryImportForm
from apps.directory.services.import_service import DirectoryImportService


from apps.directory.relations.models import (
    GroupType, TypeModelGroup, ExecutionGroup, ColorGroup, SeriesGroup, GroupCharacteristic,
)


class ProductCharacteristicInline(admin.TabularInline):
    model = ProductCharacteristic
    form = ProductCharacteristicAdminForm
    extra = 0
    classes = ("product-characteristics",)
    fields = ("characteristic", "value", "status")

    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)

        # Фильтрация характеристик по связи GroupCharacteristic
        char_field = formset.form.base_fields["characteristic"]
        if obj and obj.group_id:
            char_ids = GroupCharacteristic.objects.filter(
                grp_group_id=obj.group_id, grp_status=True
            ).values_list("grp_characteristic_id", flat=True)
            char_field.queryset = char_field.queryset.filter(pk__in=char_ids)

        gc_admin = self.admin_site._registry.get(GroupCharacteristic)
        if not isinstance(char_field.widget, RelatedFieldWidgetWrapper):
            char_field.widget = RelatedFieldWidgetWrapper(
                char_field.widget,
                ProductCharacteristic._meta.get_field("characteristic").remote_field,
                self.admin_site,
                can_add_related=bool(gc_admin and gc_admin.has_add_permission(request)),
            )

        value_field = formset.form.base_fields["value"]
        if not isinstance(value_field.widget, RelatedFieldWidgetWrapper):
            related_admin = self.admin_site._registry.get(CharacteristicValue)
            value_field.widget = RelatedFieldWidgetWrapper(
                value_field.widget,
                ProductCharacteristic._meta.get_field("value_reference").remote_field,
                self.admin_site,
                can_add_related=bool(related_admin and related_admin.has_add_permission(request)),
                can_change_related=bool(related_admin and related_admin.has_change_permission(request)),
                can_delete_related=bool(related_admin and related_admin.has_delete_permission(request)),
                can_view_related=bool(related_admin and related_admin.has_view_permission(request)),
            )
        unit_field = formset.form.base_fields["unit"]
        if not isinstance(unit_field.widget, RelatedFieldWidgetWrapper):
            unit_admin = self.admin_site._registry.get(Unit)
            unit_field.widget = RelatedFieldWidgetWrapper(
                unit_field.widget,
                ProductCharacteristic._meta.get_field("unit").remote_field,
                self.admin_site,
                can_add_related=bool(unit_admin and unit_admin.has_add_permission(request)),
                can_change_related=bool(unit_admin and unit_admin.has_change_permission(request)),
                can_delete_related=bool(unit_admin and unit_admin.has_delete_permission(request)),
                can_view_related=bool(unit_admin and unit_admin.has_view_permission(request)),
            )
        return formset


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ("image", "position", "status")
    ordering = ("position", "id")


class ProductAdmin(DirectoryExportAdminMixin, TranslationAdmin):

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        group_id = obj.group_id if obj and obj.group_id else None

        if group_id:
            # type — по GroupType
            type_ids = GroupType.objects.filter(
                group_id=group_id, status=True
            ).values_list("type_id", flat=True)
            form.base_fields["type"].queryset = (
                form.base_fields["type"].queryset.filter(pk__in=type_ids)
            )

            # type_model — по TypeModelGroup
            mdl_ids = TypeModelGroup.objects.filter(
                group_id=group_id, status=True
            ).values_list("type_model_id", flat=True)
            form.base_fields["type_model"].queryset = (
                form.base_fields["type_model"].queryset.filter(pk__in=mdl_ids)
            )

            # execution — по ExecutionGroup
            exc_ids = ExecutionGroup.objects.filter(
                group_id=group_id, status=True
            ).values_list("execution_id", flat=True)
            form.base_fields["execution"].queryset = (
                form.base_fields["execution"].queryset.filter(pk__in=exc_ids)
            )

            # color — по ColorGroup
            clr_ids = ColorGroup.objects.filter(
                group_id=group_id, status=True
            ).values_list("color_id", flat=True)
            form.base_fields["color"].queryset = (
                form.base_fields["color"].queryset.filter(pk__in=clr_ids)
            )

            # series — по SeriesGroup
            ser_ids = SeriesGroup.objects.filter(
                group_id=group_id, status=True
            ).values_list("series_id", flat=True)
            form.base_fields["series"].queryset = (
                form.base_fields["series"].queryset.filter(pk__in=ser_ids)
            )

        return form

    actions = ("copy_selected_products",)

    @admin.action(description=_("Copy selected products"))
    def copy_selected_products(self, request, queryset):
        copied = 0
        with transaction.atomic():
            for product in queryset.prefetch_related("characteristics", "images"):
                base_article = f"{product.prd_article} Copy"
                article = base_article
                suffix = 2
                while Product.objects.filter(prd_article=article).exists():
                    article = f"{base_article}-{suffix}"
                    suffix += 1

                values = {}
                for field in Product._meta.concrete_fields:
                    if field.primary_key or field.name in {"prd_code", "prd_article", "date_created"}:
                        continue
                    values[field.attname] = getattr(product, field.attname)

                duplicate = Product(**values, prd_article=article)
                duplicate.save()

                for characteristic in product.characteristics.all():
                    characteristic_values = {
                        field.attname: getattr(characteristic, field.attname)
                        for field in ProductCharacteristic._meta.concrete_fields
                        if not field.primary_key and field.name != "product"
                    }
                    ProductCharacteristic.objects.create(
                        product=duplicate,
                        **characteristic_values,
                    )
                for image in product.images.all():
                    ProductImage.objects.create(
                        product=duplicate,
                        image=image.image.name,
                        position=image.position,
                        status=image.status,
                    )
                copied += 1

        self.message_user(
            request,
            _("Created %(count)s product copies.") % {"count": copied},
            messages.SUCCESS,
        )

    list_display = ("prd_code", "prd_article", "prd_name_ru", "status", "date_created")
    list_filter = ("status", "type")
    search_fields = (
        "prd_code",
        "prd_article",
        "prd_name_en",
        "prd_name_ru",
        "prd_name_uk",
    )
    readonly_fields = (
        "prd_code",
        "date_created",
        "prd_name_ru",
        "prd_name_uk",
        "prd_name_en",
        "prd_description_ru",
        "prd_description_uk",
        "prd_description_en",
        "prd_characteristics_ru",
        "prd_characteristics_uk",
        "prd_characteristics_en",
    )
    inlines = (ProductCharacteristicInline, ProductImageInline)
    fieldsets = (
        (
            None,
            {"fields": ("prd_code", "prd_article", ("prd_name_ru", "prd_name_uk", "prd_name_en"))},
        ),
        (
            _("Product classification"),
            {
                "classes": ("product-classification",),
                "fields": (
                    "category", "group", "type", "type_model", "execution",
                    "protection_degree", "color", "supply_variant", "brand", "series",
                )
            },
        ),
        (
            _("Details"),
            {
                "classes": ("product-details",),
                "fields": (
                    "prd_description", "prd_characteristics", "prd_notes",
                    "status", "date_created",
                    "packaging", "sales_unit", "barcode",
                ),
            },
        ),
    )

    class Media:
        js = (
            "admin/catalog/product_form_order.js",
            "admin/catalog/product_characteristic_values_v5.js",
        )

    def import_from_excel(self, request):
        form = DirectoryImportForm(request.POST or None, request.FILES or None)
        if request.method == "POST" and form.is_valid():
            try:
                headers, rows = DirectoryImportService.read_workbook(
                    form.cleaned_data["file"]
                )
                DirectoryImportService.validate_headers(self.model, headers)
                if not rows:
                    raise ValidationError(_("The Excel file contains no data rows."))
                result = ProductImportService.import_rows(rows)
                for error in result["errors"]:
                    messages.error(
                        request,
                        _("Row %(row)s: %(message)s") % error,
                    )
                if result["cancelled"]:
                    messages.error(
                        request,
                        _(
                            "Import cancelled: more than 10 rows contain errors; "
                            "no changes were saved."
                        ),
                    )
                else:
                    messages.success(
                        request,
                        _("Import completed. Created: %(created)s; updated: %(updated)s.")
                        % result,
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
                form.add_error("file", _("The uploaded file is not a valid Excel workbook."))

        context = {
            **self.admin_site.each_context(request),
            "title": _("Import products from Excel"),
            "opts": self.model._meta,
            "form": form,
        }
        return render(request, "admin/common/directory/import_form.html", context)


class ProductNameRuleComponentInlineFormSet(BaseInlineFormSet):
    def next_position(self):
        max_position = self.get_queryset().aggregate(max_position=Max("position"))[
            "max_position"
        ] or 0
        return max_position + 1

    def _construct_form(self, i, **kwargs):
        form = super()._construct_form(i, **kwargs)
        initial_count = self.initial_form_count()
        if not self.is_bound and isinstance(i, int) and i >= initial_count:
            form.initial["position"] = self.next_position() + i - initial_count
        return form

    @property
    def empty_form(self):
        form = super().empty_form
        if not self.is_bound:
            form.initial["position"] = self.next_position()
        return form


class ProductNameRuleComponentInline(admin.TabularInline):
    model = ProductNameRuleComponent
    extra = 1
    fields = ("position", "component", "characteristic")
    ordering = ("position",)
    formset = ProductNameRuleComponentInlineFormSet

    class Media:
        js = ("admin/catalog/product_name_rule_v2.js",)


@admin.register(Product)
class RegisteredProductAdmin(ProductAdmin):
    pass


@admin.register(ProductImage)
class ProductImageAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    list_display = ("id", "product", "image", "position", "status")
    list_filter = ("status",)
    search_fields = ("product__prd_code", "product__prd_article")
    list_select_related = ("product",)
    ordering = ("product__prd_article", "position", "id")
    actions_on_top = True
    actions_on_bottom = False

    def import_from_excel(self, request):
        form = DirectoryImportForm(request.POST or None, request.FILES or None)
        if request.method == "POST" and form.is_valid():
            try:
                headers, rows = DirectoryImportService.read_workbook(
                    form.cleaned_data["file"]
                )
                required = {"product_value", "image", "position"}
                missing = required - set(headers)
                if missing:
                    raise ValidationError(
                        _("Required columns are missing: %(columns)s.")
                        % {"columns": ", ".join(sorted(missing))}
                    )
                if not rows:
                    raise ValidationError(_("The Excel file contains no data rows."))

                with transaction.atomic():
                    for row in rows:
                        values = row["values"]
                        product_code = str(values.get("product_value") or "").strip()
                        product = Product.objects.filter(prd_code=product_code).first()
                        if product is None:
                            raise ValidationError(
                                _("Row %(row)s: product code '%(code)s' was not found.")
                                % {"row": row["row_number"], "code": product_code}
                            )

                        image_name = str(values.get("image") or "").strip()
                        if not image_name:
                            raise ValidationError(
                                _("Row %(row)s: image path is required.")
                                % {"row": row["row_number"]}
                            )

                        try:
                            position = int(values["position"])
                        except (TypeError, ValueError) as exc:
                            raise ValidationError(
                                _("Row %(row)s: position must be an integer.")
                                % {"row": row["row_number"]}
                            ) from exc

                        raw_id = values.get("id")
                        image = None
                        if raw_id not in (None, ""):
                            try:
                                image = ProductImage.objects.get(pk=int(raw_id))
                            except (TypeError, ValueError, ProductImage.DoesNotExist) as exc:
                                raise ValidationError(
                                    _("Row %(row)s: image ID is invalid.")
                                    % {"row": row["row_number"]}
                                ) from exc

                        if image is None:
                            image = ProductImage()
                        image.product = product
                        image.image = image_name
                        image.position = position
                        raw_status = values.get("status", True)
                        if isinstance(raw_status, str):
                            normalized_status = raw_status.strip().lower()
                            if normalized_status not in {
                                "true", "false", "1", "0", "yes", "no"
                            }:
                                raise ValidationError(
                                    _("Row %(row)s: status must be true or false.")
                                    % {"row": row["row_number"]}
                                )
                            image.status = normalized_status in {"true", "1", "yes"}
                        else:
                            image.status = bool(raw_status)
                        image.full_clean()
                        image.save()

                messages.success(
                    request,
                    _("Photo import completed successfully."),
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
            "title": _("Import product photos from Excel"),
            "opts": self.model._meta,
            "form": form,
        }
        return render(
            request,
            "admin/common/directory/import_form.html",
            context,
        )


@admin.register(ProductNameRule)
class ProductNameRuleAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    list_display = ("pnr_code", "group")
    inlines = (ProductNameRuleComponentInline,)
