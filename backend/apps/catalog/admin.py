"""Admin configuration for product catalog models."""

from zipfile import BadZipFile
from io import BytesIO
from decimal import Decimal, InvalidOperation
from pathlib import PurePosixPath

from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import Max
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.html import format_html, linebreaks
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TranslationAdmin  # type: ignore
from openpyxl.utils.exceptions import InvalidFileException  # type: ignore
from django.forms.models import BaseInlineFormSet
from django.contrib.admin.widgets import RelatedFieldWidgetWrapper
from apps.directory.characteristics.models import (
    Characteristic,
    CharacteristicValue,
    Unit,
)

from apps.catalog.models import (
    Product,
    ProductDescriptionRule,
    ProductDescriptionRuleComponent,
    ProductCharacteristic,
    ProductImage,
    ProductNameRule,
    ProductNameRuleComponent,
)
from apps.catalog.forms import ProductCharacteristicAdminForm
from apps.catalog.services.product_import import ProductImportService
from apps.directory.services.export_admin import (
    DirectoryExportAdminMixin,
    DirectoryImportForm,
)
from apps.directory.services.import_service import DirectoryImportService
from django.http import HttpResponse
from openpyxl import Workbook
from apps.catalog.services.descriptions import ProductDescriptionService


from apps.directory.relations.models import (
    GroupType,
    TypeModelGroup,
    ExecutionGroup,
    ColorGroup,
    SeriesGroup,
    GroupCharacteristic,
)


def image_preview(image_field, size=60):
    if not image_field:
        return "—"
    try:
        image_name = image_field.name
        if default_storage.exists(image_name):
            url = image_field.url
        else:
            image_basename = PurePosixPath(image_name).name
            image_stem = PurePosixPath(image_basename).stem
            _, filenames = default_storage.listdir("")
            matches = [
                filename
                for filename in filenames
                if PurePosixPath(filename).stem == image_stem
            ]
            if len(matches) != 1:
                return "—"
            url = default_storage.url(matches[0])
    except (AttributeError, NotImplementedError, OSError, ValueError):
        return "—"
    return format_html(
        '<img src="{}" alt="" style="width: {}px; height: {}px; '
        'object-fit: cover; border-radius: 4px;" />',
        url,
        size,
        size,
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
                can_add_related=bool(
                    related_admin and related_admin.has_add_permission(request)
                ),
                can_change_related=bool(
                    related_admin and related_admin.has_change_permission(request)
                ),
                can_delete_related=bool(
                    related_admin and related_admin.has_delete_permission(request)
                ),
                can_view_related=bool(
                    related_admin and related_admin.has_view_permission(request)
                ),
            )
        unit_field = formset.form.base_fields["unit"]
        if not isinstance(unit_field.widget, RelatedFieldWidgetWrapper):
            unit_admin = self.admin_site._registry.get(Unit)
            unit_field.widget = RelatedFieldWidgetWrapper(
                unit_field.widget,
                ProductCharacteristic._meta.get_field("unit").remote_field,
                self.admin_site,
                can_add_related=bool(
                    unit_admin and unit_admin.has_add_permission(request)
                ),
                can_change_related=bool(
                    unit_admin and unit_admin.has_change_permission(request)
                ),
                can_delete_related=bool(
                    unit_admin and unit_admin.has_delete_permission(request)
                ),
                can_view_related=bool(
                    unit_admin and unit_admin.has_view_permission(request)
                ),
            )
        return formset


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ("image_preview", "image", "position", "status")
    readonly_fields = ("image_preview",)
    ordering = ("position", "id")

    @admin.display(description=_("Preview"))
    def image_preview(self, obj):
        return image_preview(obj.image if obj else None, size=80)


class ProductAdmin(DirectoryExportAdminMixin, TranslationAdmin):
    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("images")

    @admin.display(description=_("Code"), ordering="prd_code")
    def code_link(self, obj):
        return obj.prd_code

    @admin.display(description=_("Article"), ordering="prd_article")
    def article_link(self, obj):
        return obj.prd_article

    @admin.display(description=_("Photo"))
    def photo_preview(self, obj):
        images = getattr(obj, "_prefetched_objects_cache", {}).get("images")
        if images is not None:
            image = next((item for item in images if item.status and item.image), None)
        else:
            image = obj.images.filter(status=True).exclude(image="").first()
        return image_preview(image.image if image else None)

    def _description_preview(self, obj, language):
        if obj is None:
            return "—"
        text = (
            getattr(obj, f"prd_description_{language}", "")
            if obj.pk
            else ProductDescriptionService.build(obj, language)
        )
        return linebreaks(text) if text else "—"

    @admin.display(description=_("Description (RU)"))
    def description_preview_ru(self, obj):
        return self._description_preview(obj, "ru")

    @admin.display(description=_("Description (UK)"))
    def description_preview_uk(self, obj):
        return self._description_preview(obj, "uk")

    @admin.display(description=_("Description (EN)"))
    def description_preview_en(self, obj):
        return self._description_preview(obj, "en")

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        group_id = obj.group_id if obj and obj.group_id else None

        if group_id:
            # type — по GroupType
            type_ids = GroupType.objects.filter(
                group_id=group_id, status=True
            ).values_list("type_id", flat=True)
            form.base_fields["type"].queryset = form.base_fields[
                "type"
            ].queryset.filter(pk__in=type_ids)

            # type_model — по TypeModelGroup
            mdl_ids = TypeModelGroup.objects.filter(
                group_id=group_id, status=True
            ).values_list("type_model_id", flat=True)
            form.base_fields["type_model"].queryset = form.base_fields[
                "type_model"
            ].queryset.filter(pk__in=mdl_ids)

            # execution — по ExecutionGroup
            exc_ids = ExecutionGroup.objects.filter(
                group_id=group_id, status=True
            ).values_list("execution_id", flat=True)
            form.base_fields["execution"].queryset = form.base_fields[
                "execution"
            ].queryset.filter(pk__in=exc_ids)

            # color — по ColorGroup
            clr_ids = ColorGroup.objects.filter(
                group_id=group_id, status=True
            ).values_list("color_id", flat=True)
            form.base_fields["color"].queryset = form.base_fields[
                "color"
            ].queryset.filter(pk__in=clr_ids)

            # series — по SeriesGroup
            ser_ids = SeriesGroup.objects.filter(
                group_id=group_id, status=True
            ).values_list("series_id", flat=True)
            form.base_fields["series"].queryset = form.base_fields[
                "series"
            ].queryset.filter(pk__in=ser_ids)

        return form

    actions = ("copy_selected_products", "refresh_selected_products")

    @admin.action(description=_("Обновить"))
    def refresh_selected_products(self, request, queryset):
        fields = (
            Product.NAME_FIELDS
            + Product.DESCRIPTION_FIELDS
            + Product.CHARACTERISTICS_FIELDS
        )
        count = queryset.count()
        Product.refresh_generated_fields(queryset, fields)
        self.message_user(
            request,
            _("Updated computed fields for %(count)s products.") % {"count": count},
            messages.SUCCESS,
        )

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
                    if field.primary_key or field.name in {
                        "prd_code",
                        "prd_article",
                        "date_created",
                    }:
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

    list_display = (
        "photo_preview",
        "code_link",
        "article_link",
        "prd_name_ru",
        "status",
        "date_created",
    )
    list_display_links = ("code_link", "article_link")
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
            {
                "fields": (
                    "prd_code",
                    "prd_article",
                    ("prd_name_ru", "prd_name_uk", "prd_name_en"),
                )
            },
        ),
        (
            _("Product classification"),
            {
                "classes": ("product-classification",),
                "fields": (
                    "category",
                    "group",
                    "type",
                    "type_model",
                    "execution",
                    "protection_degree",
                    "color",
                    "supply_variant",
                    "brand",
                    "series",
                ),
            },
        ),
        (
            _("Details"),
            {
                "classes": ("product-details",),
                "fields": (
                    "prd_description",
                    "prd_characteristics",
                    "prd_notes",
                    "status",
                    "date_created",
                    "packaging",
                    "sales_unit",
                    "barcode",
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
                        _(
                            "Import completed. Created: %(created)s; updated: %(updated)s."
                        )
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
                form.add_error(
                    "file", _("The uploaded file is not a valid Excel workbook.")
                )

        context = {
            **self.admin_site.each_context(request),
            "title": _("Import products from Excel"),
            "opts": self.model._meta,
            "form": form,
        }
        return render(request, "admin/common/directory/import_form.html", context)


class ProductNameRuleComponentInlineFormSet(BaseInlineFormSet):
    def next_position(self):
        max_position = (
            self.get_queryset().aggregate(max_position=Max("position"))["max_position"]
            or 0
        )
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


class ProductDescriptionRuleComponentInlineFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return

        forms = [form for form in self.forms if form.cleaned_data]
        classifiers = [form.instance.classifier for form in forms]
        expected = {
            classifier
            for classifier, _label in ProductDescriptionRuleComponent.CLASSIFIER_CHOICES
        }
        positions = [form.cleaned_data["position"] for form in forms]
        if len(classifiers) != len(expected) or set(classifiers) != expected:
            raise ValidationError(
                _("The description rule must include every source exactly once.")
            )
        if len(positions) != len(set(positions)):
            raise ValidationError(
                _("Each description source must have a unique position.")
            )


class ProductDescriptionRuleComponentInline(admin.TabularInline):
    model = ProductDescriptionRuleComponent
    formset = ProductDescriptionRuleComponentInlineFormSet
    fields = ("position", "classifier")
    readonly_fields = ("classifier",)
    ordering = ("position", "pk")
    extra = 0
    min_num = len(ProductDescriptionRuleComponent.CLASSIFIER_CHOICES)
    max_num = len(ProductDescriptionRuleComponent.CLASSIFIER_CHOICES)
    can_delete = False


@admin.register(Product)
class RegisteredProductAdmin(ProductAdmin):
    pass


@admin.register(ProductDescriptionRule)
class ProductDescriptionRuleAdmin(admin.ModelAdmin):
    fields = ()
    inlines = (ProductDescriptionRuleComponentInline,)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_related(self, request, form, formsets, change):
        rule_changed = any(
            formset.model is ProductDescriptionRuleComponent and formset.has_changed()
            for formset in formsets
        )
        super().save_related(request, form, formsets, change)
        if rule_changed:
            Product.refresh_generated_fields(
                Product.objects.all(),
                Product.DESCRIPTION_FIELDS,
            )


@admin.register(ProductImage)
class ProductImageAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    import_export_fields = ("id", "product_value", "image", "position", "status")
    list_display = ("id", "product", "image_preview", "position", "status")
    readonly_fields = ("image_preview",)
    fields = ("product", "image_preview", "image", "position", "status")

    @admin.display(description=_("Preview"))
    def image_preview(self, obj):
        return image_preview(obj.image if obj else None, size=80)

    def export_to_excel(self, request):
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "product_images"
        worksheet.append(self.import_export_fields)

        for obj in self.model.objects.select_related("product").order_by("id"):
            worksheet.append(
                (
                    obj.pk,
                    obj.product.prd_article,
                    obj.image.name or None,
                    obj.position,
                    obj.status,
                )
            )

        output = BytesIO()
        workbook.save(output)
        output.seek(0)
        response = HttpResponse(
            output.getvalue(),
            content_type=(
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            ),
        )
        response["Content-Disposition"] = 'attachment; filename="product_images.xlsx"'
        return response

    def _import_rows(self, rows):
        created = 0
        updated = 0

        with transaction.atomic():
            for row in rows:
                values = row["values"]
                row_number = row["row_number"]

                product_value = str(values.get("product_value") or "").strip()
                product = Product.objects.filter(prd_code=product_value).first()
                if product is None:
                    product = Product.objects.filter(prd_article=product_value).first()
                if product is None:
                    raise ValidationError(
                        _("Row %(row)s: product '%(value)s' was not found.")
                        % {"row": row_number, "value": product_value}
                    )

                raw_id = values.get("id")
                instance = None
                if raw_id not in (None, ""):
                    if isinstance(raw_id, float) and raw_id.is_integer():
                        raw_id = int(raw_id)
                    try:
                        image_id = int(raw_id)
                    except (TypeError, ValueError) as exc:
                        raise ValidationError(
                            _("Row %(row)s: image ID is invalid.") % {"row": row_number}
                        ) from exc

                    instance = self.model.objects.filter(pk=image_id).first()
                    if instance is None:
                        raise ValidationError(
                            _("Row %(row)s: image ID '%(id)s' was not found.")
                            % {"row": row_number, "id": image_id}
                        )

                is_new = instance is None
                if is_new:
                    instance = self.model()

                instance.product = product
                image_path = values.get("image")
                if image_path is not None and str(image_path).strip():
                    instance.image = str(image_path).strip()
                elif is_new:
                    raise ValidationError(
                        _("Row %(row)s: image is required.") % {"row": row_number}
                    )

                raw_position = values.get("position")
                if raw_position not in (None, ""):
                    if isinstance(raw_position, float) and raw_position.is_integer():
                        raw_position = int(raw_position)
                    try:
                        instance.position = int(raw_position)
                    except (TypeError, ValueError) as exc:
                        raise ValidationError(
                            _("Row %(row)s: position must be an integer.")
                            % {"row": row_number}
                        ) from exc

                raw_status = values.get("status")
                if raw_status not in (None, ""):
                    if isinstance(raw_status, str):
                        normalized_status = raw_status.strip().lower()
                        if normalized_status not in {
                            "true",
                            "false",
                            "1",
                            "0",
                            "yes",
                            "no",
                        }:
                            raise ValidationError(
                                _("Row %(row)s: status must be true or false.")
                                % {"row": row_number}
                            )
                        instance.status = normalized_status in {"true", "1", "yes"}
                    elif raw_status in (0, 1, False, True):
                        instance.status = bool(raw_status)
                    else:
                        raise ValidationError(
                            _("Row %(row)s: status must be true or false.")
                            % {"row": row_number}
                        )

                instance.full_clean()
                instance.save()
                if is_new:
                    created += 1
                else:
                    updated += 1

        return created, updated

    def import_from_excel(self, request):
        form = DirectoryImportForm(request.POST or None, request.FILES or None)

        if request.method == "POST" and form.is_valid():
            try:
                headers, rows = DirectoryImportService.read_workbook(
                    form.cleaned_data["file"]
                )
                missing = set(self.import_export_fields) - set(headers)
                if missing:
                    raise ValidationError(
                        _("Required columns are missing: %(columns)s.")
                        % {"columns": ", ".join(sorted(missing))}
                    )
                if not rows:
                    raise ValidationError(_("The Excel file contains no data rows."))

                created, updated = self._import_rows(rows)
                messages.success(
                    request,
                    _("Import completed. Created: %(created)s; updated: %(updated)s.")
                    % {"created": created, "updated": updated},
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
        return render(request, "admin/common/directory/import_form.html", context)


@admin.register(ProductNameRule)
class ProductNameRuleAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    list_display = ("pnr_code", "group")
    inlines = (ProductNameRuleComponentInline,)


@admin.register(ProductCharacteristic)
class ProductCharacteristicAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    form = ProductCharacteristicAdminForm
    list_display = (
        "id",
        "phr_code",
        "product",
        "characteristic",
        "display_value",
        "display_unit",
        "status",
    )
    list_filter = ("status", "value_type", "characteristic")
    search_fields = (
        "phr_code",
        "product__prd_code",
        "product__prd_article",
        "characteristic__chr_name",
        "value_text",
    )
    list_select_related = (
        "product",
        "characteristic",
        "unit",
        "value_reference",
    )
    ordering = ("product__prd_article", "characteristic__chr_name", "id")
    actions_on_top = True
    actions_on_bottom = False

    @admin.display(description=_("Value"), ordering="value_text")
    def display_value(self, obj):
        if obj.value_reference_id:
            return obj.value_reference
        if obj.value_text is not None:
            return obj.value_text
        if obj.value_number is not None:
            return obj.value_number
        if obj.value_boolean is not None:
            return obj.value_boolean
        return "—"

    @admin.display(description=_("Unit"), ordering="unit")
    def display_unit(self, obj):
        unit = obj.unit or obj.characteristic.chr_unit
        return unit.unt_name if unit else "—"

    def export_to_excel(self, request):
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "product_characteristics"
        worksheet.append(
            (
                "id",
                "phr_code",
                "product_value",
                "characteristic_value",
                "unit_value",
                "value",
                "status",
            )
        )

        for obj in self.model.objects.select_related(
            "product", "characteristic", "unit", "value_reference"
        ).order_by("id"):
            worksheet.append(
                (
                    obj.pk,
                    obj.phr_code,
                    obj.product.prd_article,
                    obj.characteristic.chr_code,
                    (obj.unit or obj.characteristic.chr_unit).unt_code
                    if (obj.unit or obj.characteristic.chr_unit)
                    else None,
                    self._export_value(obj),
                    obj.status,
                )
            )

        output = BytesIO()
        workbook.save(output)
        output.seek(0)

        response = HttpResponse(
            output.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = (
            'attachment; filename="product_characteristics.xlsx"'
        )
        return response

    @staticmethod
    def _export_value(obj):
        if obj.value_reference_id:
            return obj.value_reference.cv_value
        if obj.value_text is not None:
            return obj.value_text
        if obj.value_number is not None:
            return str(obj.value_number)
        if obj.value_boolean is not None:
            return "true" if obj.value_boolean else "false"
        return None

    def import_from_excel(self, request):
        form = DirectoryImportForm(request.POST or None, request.FILES or None)

        if request.method == "POST" and form.is_valid():
            try:
                headers, rows = DirectoryImportService.read_workbook(
                    form.cleaned_data["file"]
                )
                required = {"product_value", "characteristic_value", "value"}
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
                        row_number = row["row_number"]

                        product_article = str(values.get("product_value") or "").strip()
                        product = Product.objects.filter(
                            prd_article=product_article
                        ).first()
                        if product is None:
                            raise ValidationError(
                                _(
                                    "Row %(row)s: product article '%(article)s' was not found."
                                )
                                % {"row": row_number, "article": product_article}
                            )

                        characteristic_code = str(
                            values.get("characteristic_value") or ""
                        ).strip()
                        characteristic = Characteristic.objects.filter(
                            chr_code=characteristic_code
                        ).first()
                        if characteristic is None:
                            raise ValidationError(
                                _(
                                    "Row %(row)s: characteristic code '%(code)s' was not found."
                                )
                                % {"row": row_number, "code": characteristic_code}
                            )

                        raw_phr_code = str(values.get("phr_code") or "").strip()

                        raw_id = values.get("id")
                        characteristic_value = None
                        if raw_id not in (None, ""):
                            try:
                                characteristic_value = (
                                    self.model.objects.select_related(
                                        "product", "characteristic"
                                    ).get(pk=int(raw_id))
                                )
                            except (
                                TypeError,
                                ValueError,
                                self.model.DoesNotExist,
                            ) as exc:
                                raise ValidationError(
                                    _("Row %(row)s: characteristic ID is invalid.")
                                    % {"row": row_number}
                                ) from exc

                        if characteristic_value is None:
                            characteristic_value = self.model.objects.filter(
                                product=product,
                                characteristic=characteristic,
                            ).first()
                        if characteristic_value is None and raw_phr_code:
                            characteristic_value = self.model.objects.filter(
                                phr_code=raw_phr_code
                            ).first()
                        if characteristic_value is None:
                            characteristic_value = self.model(
                                product=product,
                                characteristic=characteristic,
                            )

                        characteristic_value.product = product
                        characteristic_value.characteristic = characteristic
                        if raw_phr_code:
                            characteristic_value.phr_code = raw_phr_code

                        unit_code = str(values.get("unit_value") or "").strip()
                        if unit_code:
                            unit = Unit.objects.filter(unt_code=unit_code).first()
                            if unit is None:
                                raise ValidationError(
                                    _(
                                        "Row %(row)s: unit code '%(code)s' was not found."
                                    )
                                    % {"row": row_number, "code": unit_code}
                                )
                            characteristic_value.unit = unit
                        else:
                            characteristic_value.unit = characteristic.chr_unit

                        raw_status = values.get("status", True)
                        if isinstance(raw_status, str):
                            normalized_status = raw_status.strip().lower()
                            if normalized_status not in {
                                "true",
                                "false",
                                "1",
                                "0",
                                "yes",
                                "no",
                            }:
                                raise ValidationError(
                                    _("Row %(row)s: status must be true or false.")
                                    % {"row": row_number}
                                )
                            characteristic_value.status = normalized_status in {
                                "true",
                                "1",
                                "yes",
                            }
                        else:
                            characteristic_value.status = bool(raw_status)

                        raw_value = values.get("value")
                        if raw_value is None:
                            raise ValidationError(
                                _("Row %(row)s: value is required.")
                                % {"row": row_number}
                            )
                        value_text = str(raw_value).strip()

                        reference = CharacteristicValue.objects.filter(
                            cv_characteristic=characteristic,
                            cv_value=value_text,
                        ).first()
                        if reference is None:
                            raise ValidationError(
                                _(
                                    "Row %(row)s: value '%(value)s' was not found for characteristic '%(characteristic)s'."
                                )
                                % {
                                    "row": row_number,
                                    "value": value_text,
                                    "characteristic": characteristic,
                                }
                            )

                        characteristic_value.value_type = characteristic.chr_value_type
                        characteristic_value.value_text = None
                        characteristic_value.value_number = None
                        characteristic_value.value_boolean = None
                        characteristic_value.value_reference = None

                        if characteristic.chr_value_type == "text":
                            characteristic_value.value_text = reference.cv_value
                        elif characteristic.chr_value_type == "number":
                            try:
                                characteristic_value.value_number = Decimal(
                                    reference.cv_value.replace(",", ".")
                                )
                            except (InvalidOperation, ValueError) as exc:
                                raise ValidationError(
                                    _(
                                        "Row %(row)s: characteristic value must be a number."
                                    )
                                    % {"row": row_number}
                                ) from exc
                        elif characteristic.chr_value_type == "boolean":
                            normalized = reference.cv_value.strip().casefold()
                            true_values = {
                                "1",
                                "true",
                                "yes",
                                "да",
                                "так",
                                "on",
                                "вкл",
                                "увімкнено",
                            }
                            false_values = {
                                "0",
                                "false",
                                "no",
                                "нет",
                                "ні",
                                "off",
                                "выкл",
                                "вимкнено",
                            }
                            if normalized in true_values:
                                characteristic_value.value_boolean = True
                            elif normalized in false_values:
                                characteristic_value.value_boolean = False
                            else:
                                raise ValidationError(
                                    _(
                                        "Row %(row)s: characteristic value must represent true or false."
                                    )
                                    % {"row": row_number}
                                )
                        elif characteristic.chr_value_type == "reference":
                            characteristic_value.value_reference = reference
                        else:
                            raise ValidationError(
                                _("Row %(row)s: unsupported characteristic value type.")
                                % {"row": row_number}
                            )

                        characteristic_value.full_clean()
                        characteristic_value.save()

                messages.success(
                    request,
                    _("Product characteristic import completed successfully."),
                )
                return redirect(
                    reverse(
                        f"admin:{self.model._meta.app_label}_"
                        f"{self.model._meta.model_name}_changelist"
                    )
                )
            except ValidationError as exc:
                form.add_error(
                    "file", "; ".join(str(message) for message in exc.messages)
                )
            except (BadZipFile, InvalidFileException, OSError):
                form.add_error(
                    "file",
                    _("The uploaded file is not a valid Excel workbook."),
                )

        context = {
            **self.admin_site.each_context(request),
            "title": _("Import product characteristics from Excel"),
            "opts": self.model._meta,
            "form": form,
        }
        return render(
            request,
            "admin/common/directory/import_form.html",
            context,
        )

    def truncate_table(self, request):
        response = super().truncate_table(request)
        if request.method == "POST":
            Product.refresh_generated_fields(
                Product.objects.all(),
                Product.NAME_FIELDS + Product.CHARACTERISTICS_FIELDS,
            )
        return response

    @admin.display(description=_("Code"), ordering="prd_code")
    def code_link(self, obj):
        url = reverse("admin:catalog_product_change", args=[obj.pk])
        return format_html('<a href="{}">{}</a>', url, obj.prd_code)

    @admin.display(description=_("Article"), ordering="prd_article")
    def article_link(self, obj):
        url = reverse("admin:catalog_product_change", args=[obj.pk])
        return format_html('<a href="{}">{}</a>', url, obj.prd_article)
