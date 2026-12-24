"""Административный интерфейс для справочников связей SmEl."""

from django.contrib import admin
from apps.directory.services.export_admin import DirectoryExportAdminMixin

from .models import (
    GroupType,
    SeriesGroup,
    SeriesProductColor,
    TypeColor,
    SeriesFrameColor,
    TypeModelGroup,
    ExecutionGroup,
    ColorGroup,
    GroupCharacteristic,
)


@admin.register(GroupType)  # Связь групп и типов
class GroupTypeAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    list_display = ("group", "type", "status")
    list_filter = ("group", "type", "status")
    search_fields = (
        "group__grp_name",
        "type__typ_name",
    )
    ordering = ("group", "type")


@admin.register(SeriesGroup)  # Связь серии и группы
class SeriesGroupAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    list_display = ("series", "group", "status")
    list_filter = ("series", "group", "status")
    search_fields = (
        "series__ser_name",
        "group__grp_name",
    )
    ordering = ("series", "group")


@admin.register(SeriesProductColor)
class SeriesProductColorAdmin(admin.ModelAdmin):
    list_display = ("series", "color", "status")

    def get_model_perms(self, request):
        return {}


@admin.register(TypeColor)
class TypeColorAdmin(admin.ModelAdmin):
    list_display = ("type", "color", "status")
    list_filter = ("status", "type")
    search_fields = ("type__typ_name", "color__clr_name")


@admin.register(SeriesFrameColor)
class SeriesFrameColorAdmin(admin.ModelAdmin):
    list_display = ("series", "color", "status")

    def get_model_perms(self, request):
        return {}


@admin.register(TypeModelGroup)  # Связь моделей и групп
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


@admin.register(ExecutionGroup)  # Связь исполнений и групп
class ExecutionGroupAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    list_display = ("execution", "group", "status")
    list_filter = ("execution", "group", "status")
    search_fields = (
        "execution__exc_name",
        "group__grp_name",
    )
    ordering = (
        "execution__exc_name",
        "group__grp_name",
    )


@admin.register(ColorGroup)  # Связь цветов и групп
class ColorGroupAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    list_display = ("color", "group", "status")
    list_filter = ("color", "group", "status")
    search_fields = (
        "color__clr_name",
        "group__grp_name",
    )
    ordering = ("color", "group")


@admin.register(GroupCharacteristic)  # Связь групп и характеристик
class GroupCharacteristicAdmin(DirectoryExportAdminMixin, admin.ModelAdmin):
    list_display = (
        "grp_group",
        "grp_characteristic",
        "grp_status",
        "date_updated",
    )
    list_filter = (
        "grp_group",
        "grp_characteristic",
        "grp_status",
    )
