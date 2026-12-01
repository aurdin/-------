"""Административный интерфейс для справочников связей SmEl."""
from django.contrib import admin
from apps.directory.services.export_admin import DirectoryExportAdminMixin

from .models import (
    GroupType,
    SeriesType,
    SeriesProductColor,
    SeriesFrameColor,
    TypeModelGroup,
    TypeExecution,
    TypeCharacteristic,
)


@admin.register(GroupType) # Связь групп и типов
class GroupTypeAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    list_display = ("group", "type", "status")
    list_filter = ("group", "type", "status")
    search_fields = (
        "group__grp_name",
        "type__typ_name",
    )
    ordering = ("group", "type")


@admin.register(SeriesType) # Связь серии и типа
class SeriesTypeAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    list_display = ("series", "type", "status")
    list_filter = ("series", "type", "status")
    search_fields = (
        "series__ser_name",
        "type__typ_name",
    )
    ordering = ("series", "type")


@admin.register(SeriesProductColor) # Связь серии и цвета продукта
class SeriesProductColorAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    list_display = ("series", "color", "status")
    list_filter = ("series", "color", "status")
    search_fields = (
        "series__ser_name",
        "color__clr_name",
    )
    ordering = (
        "series__ser_name",
        "color__clr_name",
    )


@admin.register(SeriesFrameColor) # Связь серии и цвета рамки
class SeriesFrameColorAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    list_display = ("series", "color", "status")
    list_filter = ("series", "color", "status")
    search_fields = (
        "series__ser_name",
        "color__clr_name",
    )
    ordering = (
        "series__ser_name",
        "color__clr_name",
    )


@admin.register(TypeModelGroup) # Связь моделей и групп
class TypeModelGroupAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    list_display = ("type_model", "group", "status")
    list_filter = ("type_model", "group", "status")
    search_fields = (
        "type_model__mdl_name",
        "group__grp_name",
    )
    ordering = (
        "type_model__mdl_name",
        "group__grp_name",
    )


@admin.register(TypeExecution) # Связь типов и исполнений
class TypeExecutionAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    list_display = ("type", "execution", "status")
    list_filter = ("type", "execution", "status")
    search_fields = (
        "type__typ_name",
        "execution__exc_name",
    )
    ordering = (
        "type__typ_name",
        "execution__exc_name",
    )

@admin.register(TypeCharacteristic) # Связь типов и характеристик
class TypeCharacteristicAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    list_display = (
        "tch_type",
        "tch_characteristic",
        "tch_status",
        "date_updated",
    )

    list_filter = (
        "tch_type",
        "tch_characteristic",
        "tch_status",
    )    