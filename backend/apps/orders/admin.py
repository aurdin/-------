from django.contrib import admin
from django.contrib import messages
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import Order, OrderStatus
from .services import change_order_status


# Заказ
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "ord_code",
        "id",
        "customer",
        "currency",
        "exchange_rate",
        "number",
        "status",
    )
    fields = (
        "number_display",
        "ord_code",
        "customer",
        "currency",
        "exchange_rate",
        "number",
        "status",
        "customer_name",
        "customer_phone",
        "delivery_first_name",
        "delivery_last_name",
        "delivery_middle_name",
        "delivery_phone",
        "delivery_country",
        "delivery_region",
        "delivery_city",
        "delivery_postal_code",
        "delivery_address_line",
        "delivery_apartment",
        "subtotal",
        "product_discount_total",
        "order_discount",
        "promotion_discount",
        "total",
        "created_at",
        "updated_at",
    )
    readonly_fields = (
        "number_display",
        "ord_code",
        "number",
        "created_at",
        "updated_at",
    )
    search_fields = ("ord_code", "number", "customer_name", "customer_phone")
    actions = (
        "confirm_orders",
        "cancel_orders",
        "mark_orders_paid",
        "mark_orders_received",
    )

    @admin.display(description=_("Order number"))
    def number_display(self, obj):
        return format_html(
            '<div style="font-size: 1.5rem; font-weight: 700;">{}</div>',
            obj.number,
        )

    def _transition_selected(self, request, queryset, new_status):
        changed = 0
        errors = []

        for order in queryset.iterator():
            try:
                change_order_status(order, new_status)
            except ValueError as exc:
                errors.append(f"{order.number}: {exc}")
            else:
                changed += 1

        if changed:
            self.message_user(
                request,
                _("Updated status for %(count)s order(s).") % {"count": changed},
                level=messages.SUCCESS,
            )
        if errors:
            self.message_user(
                request,
                _("Could not update: %(orders)s") % {"orders": "; ".join(errors)},
                level=messages.ERROR,
            )

    @admin.action(description=_("Confirm selected orders"))
    def confirm_orders(self, request, queryset):
        self._transition_selected(request, queryset, OrderStatus.CONFIRMED)

    @admin.action(description=_("Cancel selected orders"))
    def cancel_orders(self, request, queryset):
        self._transition_selected(request, queryset, OrderStatus.CANCELLED)

    @admin.action(description=_("Mark selected orders as paid"))
    def mark_orders_paid(self, request, queryset):
        self._transition_selected(request, queryset, OrderStatus.PROCESSING)

    @admin.action(description=_("Mark selected orders as received by customer"))
    def mark_orders_received(self, request, queryset):
        self._transition_selected(request, queryset, OrderStatus.COMPLETED)
