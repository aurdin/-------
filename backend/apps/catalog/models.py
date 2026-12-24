"""Модели приложения каталога."""

from django.core.exceptions import ValidationError
from django.db import models
from django.contrib.postgres.indexes import GinIndex
from django.db.models import Prefetch
from django.utils.translation import gettext_lazy as _

from apps.catalog.services.codes import generate_code
from apps.directory.characteristics.models import (
    Characteristic,
    CharacteristicValue,
    Unit,
)
from apps.directory.common.models import (
    Brand,
    Category,
    Color,
    Execution,
    Group,
    ProtectionDegree,
    Series,
    SupplyVariant,
    Type,
    TypeModel,
)


# Перечень продуктов
class Product(models.Model):
    NAME_FIELDS = tuple(f"prd_name_{language}" for language in ("en", "ru", "uk"))
    DESCRIPTION_FIELDS = tuple(
        f"prd_description_{language}" for language in ("en", "ru", "uk")
    )
    CHARACTERISTICS_FIELDS = tuple(
        f"prd_characteristics_{language}" for language in ("en", "ru", "uk")
    )
    NAME_INPUT_FIELDS = frozenset(
        (
            "group",
            "group_id",
            "type",
            "type_id",
            "type_model",
            "type_model_id",
            "execution",
            "execution_id",
            "protection_degree",
            "protection_degree_id",
            "color",
            "color_id",
            "supply_variant",
            "supply_variant_id",
            "brand",
            "brand_id",
            "series",
            "series_id",
        )
    )
    CLASSIFIER_FIELDS = NAME_INPUT_FIELDS | frozenset(("category", "category_id"))
    CLASSIFIER_ID_FIELDS = frozenset(
        field for field in CLASSIFIER_FIELDS if field.endswith("_id")
    )
    SNAPSHOT_FIELDS = CLASSIFIER_ID_FIELDS | frozenset(
        NAME_FIELDS + DESCRIPTION_FIELDS + CHARACTERISTICS_FIELDS
    )

    prd_code = models.CharField(_("Code"), max_length=20, unique=True, editable=False)
    prd_article = models.CharField(_("Article"), max_length=255, unique=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
        verbose_name=_("Category"),
    )
    group = models.ForeignKey(
        Group,
        on_delete=models.PROTECT,
        related_name="products",
        verbose_name=_("Group"),
    )
    brand = models.ForeignKey(
        Brand,
        on_delete=models.PROTECT,
        related_name="products",
        null=True,
        blank=True,
        verbose_name=_("Brand"),
    )
    series = models.ForeignKey(
        Series,
        on_delete=models.PROTECT,
        related_name="products",
        null=True,
        blank=True,
        verbose_name=_("Series"),
    )
    type = models.ForeignKey(
        Type, on_delete=models.PROTECT, related_name="products", verbose_name=_("Type")
    )
    type_model = models.ForeignKey(
        TypeModel,
        on_delete=models.PROTECT,
        related_name="products",
        null=True,
        blank=True,
        verbose_name=_("Type model"),
    )
    execution = models.ForeignKey(
        Execution,
        on_delete=models.PROTECT,
        related_name="products",
        null=True,
        blank=True,
        verbose_name=_("Execution"),
    )
    protection_degree = models.ForeignKey(
        ProtectionDegree,
        on_delete=models.PROTECT,
        related_name="products",
        null=True,
        blank=True,
        verbose_name=_("Protection degree"),
    )
    color = models.ForeignKey(
        Color,
        on_delete=models.PROTECT,
        related_name="products",
        null=True,
        blank=True,
        verbose_name=_("Color"),
    )
    supply_variant = models.ForeignKey(
        SupplyVariant,
        on_delete=models.PROTECT,
        related_name="products",
        null=True,
        blank=True,
        verbose_name=_("Supply variant"),
    )
    prd_name = models.CharField(_("Name"), max_length=1024, blank=True)
    prd_description = models.TextField(_("Description"), blank=True)
    prd_characteristics = models.TextField(_("Characteristics"), blank=True)
    prd_notes = models.TextField(_("Notes"), blank=True)
    status = models.BooleanField(_("Status"), default=True)
    packaging = models.TextField(_("Packaging"), null=True, blank=True)
    sales_unit = models.CharField(_("Sales unit"), max_length=50, blank=True)
    barcode = models.CharField(_("Barcode"), max_length=255, null=True, blank=True)
    date_created = models.DateTimeField(_("Date created"), auto_now_add=True)

    class Meta:
        db_table = "catalog_product"
        ordering = ("prd_article",)
        verbose_name = _("Product")
        verbose_name_plural = _("Products")
        indexes = (
            models.Index(
                fields=("status", "category"),
                name="idx_product_status_category",
            ),
            models.Index(
                fields=("status", "type"),
                name="idx_product_status_type",
            ),
            GinIndex(
                fields=("barcode",),
                opclasses=("gin_trgm_ops",),
                name="idx_product_barcode_trgm",
            ),
        )

    @classmethod
    def from_db(cls, db, field_names, values):
        product = super().from_db(db, field_names, values)
        product._generated_snapshot = {
            field: getattr(product, field)
            for field in cls.SNAPSHOT_FIELDS
            if field in field_names
        }
        return product

    def save(self, *args, **kwargs):
        if not self.prd_code:
            self.prd_code = generate_code(type(self), "prd_code")

        update_fields = kwargs.get("update_fields")
        if update_fields is None:
            generated_fields = self._generated_fields_for_changes()
        else:
            update_fields = tuple(update_fields)
            requested_fields = set(update_fields)
            generated_fields = set()
            if requested_fields & (self.NAME_INPUT_FIELDS | set(self.NAME_FIELDS)):
                generated_fields.update(self.NAME_FIELDS)
            if requested_fields & (
                self.CLASSIFIER_FIELDS | set(self.DESCRIPTION_FIELDS)
            ):
                generated_fields.update(self.DESCRIPTION_FIELDS)
            generated_fields.update(requested_fields & set(self.CHARACTERISTICS_FIELDS))
            generated_fields = tuple(
                field
                for field in (
                    self.NAME_FIELDS
                    + self.DESCRIPTION_FIELDS
                    + self.CHARACTERISTICS_FIELDS
                )
                if field in generated_fields
            )

        if generated_fields:
            self.populate_generated_fields(generated_fields)
            if update_fields is not None:
                kwargs["update_fields"] = tuple(
                    dict.fromkeys((*update_fields, *generated_fields))
                )

        super().save(*args, **kwargs)
        self._refresh_generated_snapshot(kwargs.get("update_fields"))

    def _generated_fields_for_changes(self):
        all_generated_fields = (
            self.NAME_FIELDS + self.DESCRIPTION_FIELDS + self.CHARACTERISTICS_FIELDS
        )
        if self._state.adding or not hasattr(self, "_generated_snapshot"):
            return all_generated_fields

        changed_fields = {
            field
            for field, original_value in self._generated_snapshot.items()
            if getattr(self, field) != original_value
        }
        if not changed_fields:
            return ()

        generated_fields = set()
        if changed_fields & self.NAME_INPUT_FIELDS:
            generated_fields.update(self.NAME_FIELDS)
        if changed_fields & self.CLASSIFIER_ID_FIELDS:
            generated_fields.update(self.DESCRIPTION_FIELDS)
        if changed_fields & set(self.NAME_FIELDS):
            generated_fields.update(self.NAME_FIELDS)
        if changed_fields & set(self.DESCRIPTION_FIELDS):
            generated_fields.update(self.DESCRIPTION_FIELDS)
        if changed_fields & set(self.CHARACTERISTICS_FIELDS):
            generated_fields.update(self.CHARACTERISTICS_FIELDS)
        return tuple(
            field for field in all_generated_fields if field in generated_fields
        )

    def _refresh_generated_snapshot(self, update_fields=None):
        if not hasattr(self, "_generated_snapshot"):
            self._generated_snapshot = {}

        if update_fields is None:
            fields = self.SNAPSHOT_FIELDS - self.get_deferred_fields()
        else:
            attname_by_name = {
                field.name: field.attname for field in self._meta.concrete_fields
            }
            fields = {
                attname_by_name.get(field, field)
                for field in update_fields
                if attname_by_name.get(field, field) in self.SNAPSHOT_FIELDS
            }
        self._generated_snapshot.update(
            {field: getattr(self, field) for field in fields}
        )

    def refresh_from_db(self, using=None, fields=None, from_queryset=None):
        super().refresh_from_db(using=using, fields=fields, from_queryset=from_queryset)
        if fields is None:
            self._refresh_generated_snapshot()
        else:
            self._refresh_generated_snapshot(fields)

    def populate_generated_fields(self, fields, description_classifiers=None):
        fields = set(fields)
        if fields & set(self.NAME_FIELDS):
            from apps.catalog.services.naming import ProductNameService

            ProductNameService.populate(self)
        if fields & set(self.DESCRIPTION_FIELDS):
            from apps.catalog.services.descriptions import ProductDescriptionService

            if description_classifiers is None:
                ProductDescriptionService.populate(self)
            else:
                ProductDescriptionService.populate(self, description_classifiers)
        if fields & set(self.CHARACTERISTICS_FIELDS):
            from apps.catalog.services.product_characteristics import (
                ProductCharacteristicsService,
            )

            ProductCharacteristicsService.populate(self)

    @classmethod
    def refresh_generated_fields(cls, products, fields, batch_size=500):
        fields = tuple(fields)
        database = products.db
        classifier_relations = (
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
        )
        products = products.select_related(*classifier_relations)
        if set(fields) & set(cls.NAME_FIELDS):
            products = products.prefetch_related(
                Prefetch(
                    "group__product_name_rule__components",
                    queryset=ProductNameRuleComponent.objects.order_by("position"),
                    to_attr="_ordered_name_components",
                ),
                Prefetch(
                    "characteristics",
                    queryset=ProductCharacteristic.objects.filter(status=True)
                    .select_related(
                        "characteristic__chr_unit",
                        "unit",
                        "value_reference",
                    )
                    .order_by("id"),
                ),
            )
        description_classifiers = None
        if set(fields) & set(cls.DESCRIPTION_FIELDS):
            from apps.catalog.services.descriptions import ProductDescriptionService

            description_classifiers = ProductDescriptionService.get_classifiers()
        batch = []

        for product in products.iterator(chunk_size=batch_size):
            if description_classifiers is None:
                product.populate_generated_fields(fields)
            else:
                product.populate_generated_fields(fields, description_classifiers)
            batch.append(product)
            if len(batch) >= batch_size:
                cls._base_manager.db_manager(database).bulk_update(
                    batch, fields, batch_size=batch_size
                )
                batch = []

        if batch:
            cls._base_manager.db_manager(database).bulk_update(
                batch, fields, batch_size=batch_size
            )

    def __str__(self):
        return self.prd_article

    @property
    def article(self):
        return self.prd_article


# Фотографии продуктов
class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
        verbose_name=_("Product"),
    )
    image = models.ImageField(
        _("Product photo"),
        upload_to="",
    )
    position = models.PositiveIntegerField(_("Position"), default=1)
    status = models.BooleanField(_("Status"), default=True)

    class Meta:
        db_table = "catalog_product_image"
        ordering = ("position", "id")
        verbose_name = _("Product photo")
        verbose_name_plural = _("Product photos")

    def __str__(self):
        return f"{self.product}: {self.position}"

    def save(self, *args, **kwargs):
        if self.image and not getattr(self.image, "_committed", True):
            field = self._meta.get_field("image")
            existing_name = field.generate_filename(self, self.image.name)
            existing_name = existing_name.replace("\\", "/")
            if field.storage.exists(existing_name):
                self.image.name = existing_name
                self.image._committed = True

        super().save(*args, **kwargs)


class ProductNameRule(models.Model):
    pnr_code = models.CharField(
        _("Code"),
        max_length=20,
        unique=True,
        editable=False,
        null=True,
        blank=True,
    )
    group = models.OneToOneField(
        Group,
        on_delete=models.CASCADE,
        related_name="product_name_rule",
        verbose_name=_("Group"),
    )

    class Meta:
        db_table = "catalog_product_name_rule"
        verbose_name = _("Product name rule")
        verbose_name_plural = _("Product name rules")

    def __str__(self):
        return str(self.group)

    def save(self, *args, **kwargs):
        if not self.pnr_code:
            self.pnr_code = generate_code(ProductNameRule, "pnr_code")
        super().save(*args, **kwargs)
        self.refresh_product_names()

    def delete(self, *args, **kwargs):
        group_id = self.group_id
        result = super().delete(*args, **kwargs)
        Product.objects.filter(group_id=group_id).update(
            prd_name_en="Без названия",
            prd_name_ru="Без названия",
            prd_name_uk="Без названия",
        )
        return result

    def refresh_product_names(self):
        Product.refresh_generated_fields(
            Product.objects.filter(group_id=self.group_id),
            Product.NAME_FIELDS,
        )


class ProductNameRuleComponent(models.Model):
    COMPONENT_TYPE = "type"
    COMPONENT_MODEL = "model"
    COMPONENT_EXECUTION = "execution"
    COMPONENT_PROTECTION = "protection_degree"
    COMPONENT_COLOR = "color"
    COMPONENT_SUPPLY = "supply_variant"
    COMPONENT_BRAND = "brand"
    COMPONENT_SERIES = "series"
    COMPONENT_CHOICES = (
        (COMPONENT_TYPE, _("Type")),
        (COMPONENT_MODEL, _("Model")),
        (COMPONENT_EXECUTION, _("Execution")),
        (COMPONENT_PROTECTION, _("Protection degree")),
        (COMPONENT_COLOR, _("Color")),
        (COMPONENT_SUPPLY, _("Supply variant")),
        (COMPONENT_BRAND, _("Brand")),
        (COMPONENT_SERIES, _("Series")),
    )

    rule = models.ForeignKey(
        ProductNameRule, on_delete=models.CASCADE, related_name="components"
    )
    component = models.CharField(
        max_length=32,
        choices=COMPONENT_CHOICES,
        blank=True,
        verbose_name=_("Component"),
    )
    characteristic = models.ForeignKey(
        Characteristic,
        on_delete=models.PROTECT,
        related_name="product_name_rule_components",
        null=True,
        blank=True,
        verbose_name=_("Characteristic"),
    )

    position = models.PositiveSmallIntegerField(verbose_name=_("Position"))

    class Meta:
        db_table = "catalog_product_name_rule_component"
        verbose_name = _("Product name rule item")
        verbose_name_plural = _("Product name rule items")
        constraints = (
            models.UniqueConstraint(
                fields=("rule", "component"),
                condition=~models.Q(component=""),
                name="uq_name_rule_component",
            ),
            models.UniqueConstraint(
                fields=("rule", "position"), name="uq_name_rule_position"
            ),
            models.UniqueConstraint(
                fields=("rule", "characteristic"),
                condition=models.Q(characteristic__isnull=False),
                name="uq_name_rule_characteristic",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(component="", characteristic__isnull=False)
                    | (~models.Q(component="") & models.Q(characteristic__isnull=True))
                ),
                name="ck_name_rule_component_xor",
            ),
        )

    def clean(self):
        super().clean()
        if bool(self.component) == bool(self.characteristic_id):
            raise ValidationError(
                {
                    "component": _(
                        "Select either a standard component or a characteristic."
                    )
                }
            )

    def __str__(self):
        return f"{self.rule}: {self.component} ({self.position})"

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        self.rule.refresh_product_names()

    def delete(self, *args, **kwargs):
        rule = self.rule
        result = super().delete(*args, **kwargs)
        rule.refresh_product_names()
        return result


class ProductDescriptionRule(models.Model):
    rule_key = models.CharField(
        _("Key"), max_length=32, unique=True, default="default", editable=False
    )

    class Meta:
        db_table = "catalog_product_description_rule"
        verbose_name = _("Product description rule")
        verbose_name_plural = _("Product description rules")

    def __str__(self):
        return str(_("Product description"))


class ProductDescriptionRuleComponent(models.Model):
    CLASSIFIER_CHOICES = (
        ("category", _("Category")),
        ("group", _("Group")),
        ("type", _("Type")),
        ("type_model", _("Type model")),
        ("execution", _("Execution")),
        ("protection_degree", _("Protection degree")),
        ("color", _("Color")),
        ("supply_variant", _("Supply variant")),
        ("brand", _("Brand")),
        ("series", _("Series")),
    )

    rule = models.ForeignKey(
        ProductDescriptionRule,
        on_delete=models.CASCADE,
        related_name="components",
        verbose_name=_("Rule"),
    )
    classifier = models.CharField(
        _("Description source"), max_length=32, choices=CLASSIFIER_CHOICES
    )
    position = models.PositiveSmallIntegerField(_("Position"))

    class Meta:
        db_table = "catalog_product_description_rule_component"
        ordering = ("position", "pk")
        verbose_name = _("Product description rule item")
        verbose_name_plural = _("Product description rule items")
        constraints = (
            models.UniqueConstraint(
                fields=("rule", "classifier"),
                name="uq_description_rule_classifier",
            ),
        )

    def __str__(self):
        return str(self.get_classifier_display())


class ProductCharacteristic(models.Model):
    VALUE_TYPE_CHOICES = Characteristic.VALUE_TYPE_CHOICES

    phr_code = models.CharField(
        _("Code"),
        max_length=20,
        unique=True,
        editable=False,
        null=True,
        blank=True,
    )
    product = models.ForeignKey(
        Product,
        to_field="prd_article",
        on_delete=models.CASCADE,
        related_name="characteristics",
    )
    characteristic = models.ForeignKey(
        Characteristic,
        on_delete=models.PROTECT,
        related_name="product_characteristics",
        verbose_name=_("Characteristic"),
    )
    unit = models.ForeignKey(
        Unit,
        on_delete=models.PROTECT,
        related_name="product_characteristics",
        null=True,
        blank=True,
        verbose_name=_("Unit"),
    )
    value_type = models.CharField(
        max_length=20,
        choices=VALUE_TYPE_CHOICES,
        default=Characteristic.VALUE_TYPE_TEXT,
        editable=False,
    )
    value_text = models.TextField(_("Value"), null=True, blank=True)
    value_number = models.DecimalField(
        _("Value"), max_digits=20, decimal_places=6, null=True, blank=True
    )
    value_boolean = models.BooleanField(_("Value"), null=True, blank=True)
    value_reference = models.ForeignKey(
        CharacteristicValue,
        on_delete=models.PROTECT,
        related_name="product_characteristics",
        null=True,
        blank=True,
        verbose_name=_("Value"),
    )
    status = models.BooleanField(_("Status"), default=True)

    class Meta:
        db_table = "catalog_product_characteristic"
        verbose_name = _("Product characteristic")
        verbose_name_plural = _("Product characteristics")
        constraints = (
            models.UniqueConstraint(
                fields=("product", "characteristic"), name="uq_product_characteristic"
            ),
        )

    def __str__(self):
        return ""

    def clean(self):
        field_by_type = {
            "text": self.value_text,
            "number": self.value_number,
            "boolean": self.value_boolean,
            "reference": self.value_reference_id,
        }
        expected = (
            self.characteristic.chr_value_type if self.characteristic_id else None
        )
        if expected not in field_by_type:
            raise ValidationError(
                {"characteristic": "Unsupported characteristic value type."}
            )
        populated = [key for key, value in field_by_type.items() if value is not None]
        if populated != [expected]:
            raise ValidationError(
                {
                    "characteristic": f"Provide only the value matching type '{expected}'."
                }
            )
        if (
            expected == "reference"
            and self.value_reference_id
            and self.value_reference.cv_characteristic_id != self.characteristic_id
        ):
            raise ValidationError(
                {
                    "value_reference": "Reference must belong to the selected characteristic."
                }
            )

    def save(self, *args, **kwargs):
        if self.characteristic_id:
            self.value_type = self.characteristic.chr_value_type
            if self.unit_id is None:
                self.unit = self.characteristic.chr_unit
        self.full_clean()
        if not self.phr_code:
            self.phr_code = generate_code(type(self), "phr_code")
        super().save(*args, **kwargs)
        self.product.save(update_fields=self.product_generated_fields())

    def delete(self, *args, **kwargs):
        product = self.product
        result = super().delete(*args, **kwargs)
        product.save(update_fields=self.product_generated_fields())
        return result

    @staticmethod
    def product_generated_fields():
        languages = ("en", "ru", "uk")
        return tuple(
            f"prd_{field}_{language}"
            for field in ("name", "characteristics")
            for language in languages
        )


class AssemblyComponent(models.Model):
    assembly_product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="assembly_components",
        verbose_name=_("Assembly product"),
    )
    component_product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="component_assemblies",
        verbose_name=_("Component product"),
    )
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        verbose_name=_("Quantity"),
    )

    class Meta:
        db_table = "catalog_assembly_component"
        constraints = (
            models.UniqueConstraint(
                fields=("assembly_product", "component_product"),
                name="uq_assembly_component_product",
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name="ck_assembly_component_quantity_positive",
            ),
        )

    def clean(self):
        super().clean()
        if self.assembly_product_id and self.component_product_id:
            if self.assembly_product_id == self.component_product_id:
                raise ValidationError(
                    {"component_product": "An assembly cannot contain itself."}
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)
