from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import CustomerAddress, CustomerProfile


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "email",
        "first_name",
        "last_name",
        "phone",
        "created_at",
    )
    list_select_related = ("user",)
    list_filter = ("created_at",)
    search_fields = (
        "user__username",
        "user__email",
        "first_name",
        "last_name",
        "middle_name",
        "phone",
    )
    ordering = ("-created_at",)
    readonly_fields = ("created_at", "updated_at")

    @admin.display(description=_("Email"), ordering="user__email")
    def email(self, obj):
        return obj.user.email


@admin.register(CustomerAddress)
class CustomerAddressAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "title",
        "first_name",
        "last_name",
        "city",
        "country",
        "phone",
        "is_default",
        "created_at",
    )
    list_select_related = ("user",)
    list_filter = ("is_default", "country", "created_at")
    search_fields = (
        "user__username",
        "user__email",
        "title",
        "first_name",
        "last_name",
        "phone",
        "city",
        "address_line",
    )
    ordering = ("-is_default", "-created_at")
    readonly_fields = ("created_at", "updated_at")
