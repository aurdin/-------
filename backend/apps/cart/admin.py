from django.contrib import admin

from .models import Cart, CartItem


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = (
        "cart_code",
        "id",
        "customer",
        "session_key",
        "status",
        "created_at",
        "updated_at",
    )
    readonly_fields = ("cart_code",)
    search_fields = ("cart_code", "session_key")
    list_filter = ("status", "created_at", "updated_at")


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = (
        "cartitem_code",
        "id",
        "cart",
        "product",
        "quantity",
        "created_at",
        "updated_at",
    )
    readonly_fields = ("cartitem_code",)
    search_fields = ("cartitem_code", "cart__cart_code", "product__name")
    list_filter = ("created_at", "updated_at")
