"""Модели связей между общими справочниками SmEl."""
from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.directory.characteristics.models import Characteristic


# 1. Связь групп и типов
class GroupType(models.Model):
    status = models.BooleanField(_("Status"), default=True)

    group = models.ForeignKey(
        "common.Group",
        verbose_name=_("Group"),
        on_delete=models.PROTECT,
        related_name="group_types",
    )

    type = models.ForeignKey(
        "common.Type",
        on_delete=models.PROTECT,
        related_name="group_types",
        verbose_name=_("Type"),
    )

    class Meta:
        db_table = "relations_group_type"
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=("group", "type"),
                name="unique_group_type",
            ),
        ]
        verbose_name = _("Group — type relationship")
        verbose_name_plural = _("Group — type relationships")
        db_table_comment = "Связь групп и типов продукции"

    def __str__(self):
        return f"{self.group} — {self.type}"


# 2. Связь серии и типа
class SeriesType(models.Model):
    status = models.BooleanField(_("Status"), default=True)

    series = models.ForeignKey(
        "common.Series",
        verbose_name=_("Series"),
        on_delete=models.PROTECT,
        related_name="series_types",
    )

    type = models.ForeignKey(
        "common.Type",
        on_delete=models.PROTECT,
        related_name="series_types",
        verbose_name=_("Type"),
    )
    """brand = models.ForeignKey(
        "common.Brand",
        on_delete=models.PROTECT,
        related_name="series_brands",
        verbose_name=_("Brand"),
    )"""

    class Meta:
        db_table = "relations_series_type"
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=("series", "type"),
                name="unique_series_type",
            ),
        ]
        verbose_name = _("Series — type relationship")
        verbose_name_plural = _("Series — type relationships")
        db_table_comment = "Связь серий и типов продукции"

    def __str__(self):
        return f"{self.series} — {self.type}"


# 3. Цвета товаров серии
class SeriesProductColor(models.Model):
    status = models.BooleanField(_("Status"), default=True)

    series = models.ForeignKey(
        "common.Series",
        verbose_name=_("Series"),
        on_delete=models.PROTECT,
        related_name="product_colors",
    )

    color = models.ForeignKey(
        "common.Color",
        on_delete=models.PROTECT,
        related_name="product_series",
        verbose_name=_("Color"),
    )

    class Meta:
        db_table = "relations_series_product_color"
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=("series", "color"),
                name="unique_series_product_color",
            ),
        ]
        verbose_name = _("Series — product color relationship")
        verbose_name_plural = _("Series — product color relationships")
        db_table_comment = "Связь серий и цветов продукции"

    def __str__(self):
        return f"{self.series} — {self.color}"


# 4. Цвета рамок серии
class SeriesFrameColor(models.Model):
    status = models.BooleanField(_("Status"), default=True)

    series = models.ForeignKey(
        "common.Series",
        verbose_name=_("Series"),
        on_delete=models.PROTECT,
        related_name="frame_colors",
    )

    color = models.ForeignKey(
        "common.Color",
        on_delete=models.PROTECT,
        related_name="frame_series",
        verbose_name=_("Color"),
    )

    class Meta:
        db_table = "relations_series_frame_color"
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=("series", "color"),
                name="unique_series_frame_color",
            ),
        ]
        verbose_name = _("Series — frame color relationship")
        verbose_name_plural = _("Series — frame color relationships")
        db_table_comment = "Связь серий и цветов рамок продукции"

    def __str__(self):
        return f"{self.series} — {self.color}"


# 5. Связь моделей и групп
class TypeModelGroup(models.Model):
    status = models.BooleanField(_("Status"), default=True)

    type_model = models.ForeignKey(
        "common.TypeModel",
        verbose_name=_("Type model"),
        on_delete=models.PROTECT,
        related_name="model_groups",
    )

    group = models.ForeignKey(
        "common.Group",
        on_delete=models.PROTECT,
        related_name="model_groups",
        verbose_name=_("Group"),
    )

    class Meta:
        db_table = "relations_type_model_group"
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=("type_model", "group"),
                name="unique_type_model_group",
            ),
        ]
        verbose_name = _("Model — group relationship")
        verbose_name_plural = _("Model — group relationships")
        db_table_comment = "Связь моделей и групп продукции"

    def __str__(self):
        return f"{self.type_model} — {self.group}"


# 6. Связь исполнений и групп
class ExecutionGroup(models.Model):
    status = models.BooleanField(_("Status"), default=True)

    execution = models.ForeignKey(
        "common.Execution",
        verbose_name=_("Execution"),
        on_delete=models.PROTECT,
        related_name="execution_groups",
    )

    group = models.ForeignKey(
        "common.Group",
        on_delete=models.PROTECT,
        related_name="execution_groups",
        verbose_name=_("Group"),
    )

    class Meta:
        db_table = "relations_execution_group"
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=("execution", "group"),
                name="unique_execution_group",
            ),
        ]
        verbose_name = _("Execution — group relationship")
        verbose_name_plural = _("Execution — group relationships")
        db_table_comment = "Связь исполнений и групп продукции"

    def __str__(self):
        return f"{self.execution} — {self.group}"

# 7. Связь типов и характеристик
class TypeCharacteristic(models.Model):
    tch_type = models.ForeignKey(
        "common.Type",
        on_delete=models.PROTECT,
        related_name="type_characteristics",
        verbose_name=_("Type"),
    )
    tch_characteristic = models.ForeignKey(
        Characteristic,
        on_delete=models.PROTECT,
        related_name="type_characteristics",
        verbose_name=_("Characteristic"),
    )
    tch_status = models.BooleanField(
        _("Status"),
        default=True,
    )
    date_created = models.DateTimeField(
        _("Date created"),
        auto_now_add=True,
    )
    date_updated = models.DateTimeField(
        _("Date updated"),
        auto_now=True,
    )

    class Meta:
        db_table = "relations_type_characteristic"
        ordering = ("tch_type", "tch_characteristic")
        verbose_name = _("Type — characteristic relationship")
        verbose_name_plural = _("Type — characteristic relationships")
        db_table_comment = "Связь типов продукции и характеристик"
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=("tch_type", "tch_characteristic"),
                name="unique_type_characteristic",
            ),
        ]

    def __str__(self):
        return f"{self.tch_type} — {self.tch_characteristic}"
    