from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext, gettext_lazy as _
from django.utils import timezone


class OrderStatus(models.TextChoices):
    NEW = "new", _("New")
    CONFIRMED = "confirmed", _("Confirmed")
    PROCESSING = "processing", _("Processing")
    COMPLETED = "completed", _("Completed")
    CANCELLED = "cancelled", _("Cancelled")


# Номер заказа
class OrderNumberSequence(models.Model):
    id = models.PositiveSmallIntegerField(
        primary_key=True,
        default=1,
        editable=False,
    )
    value = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Last order number"),
    )

    class Meta:
        verbose_name = _("Order number sequence")
        verbose_name_plural = _("Order number sequences")
        constraints = (
            models.CheckConstraint(
                condition=models.Q(value__gte=0),
                name="ck_order_number_sequence_nonnegative",
            ),
        )

    def __str__(self):
        return str(self.value)


# Заказ
class Order(models.Model):
    ord_code = models.CharField(
        _("Business code"),
        max_length=20,
        unique=True,
        editable=False,
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="orders",
        null=True,
        blank=True,
        verbose_name=_("Customer"),
    )
    currency = models.ForeignKey(
        "prices.Currency",
        on_delete=models.PROTECT,
        related_name="orders",
        verbose_name=_("Currency"),
    )
    exchange_rate = models.DecimalField(
        max_digits=18,
        decimal_places=8,
        null=True,
        blank=True,
        verbose_name=_("Exchange rate"),
    )
    number = models.CharField(
        max_length=30,
        unique=True,
        editable=False,
        verbose_name=_("Order number"),
    )
    status = models.CharField(
        max_length=20,
        choices=OrderStatus.choices,
        default=OrderStatus.NEW,
        verbose_name=_("Status"),
    )

    customer_name = models.CharField(
        max_length=450,
        verbose_name=_("Customer name"),
    )
    customer_phone = models.CharField(
        max_length=30,
        verbose_name=_("Customer phone"),
    )

    delivery_first_name = models.CharField(
        max_length=150,
        verbose_name=_("Delivery first name"),
    )
    delivery_last_name = models.CharField(
        max_length=150,
        verbose_name=_("Delivery last name"),
    )
    delivery_middle_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name=_("Delivery middle name"),
    )
    delivery_phone = models.CharField(
        max_length=30,
        verbose_name=_("Delivery phone"),
    )
    delivery_country = models.CharField(
        max_length=100,
        verbose_name=_("Delivery country"),
    )
    delivery_region = models.CharField(
        max_length=150,
        blank=True,
        verbose_name=_("Delivery region"),
    )
    delivery_city = models.CharField(
        max_length=150,
        verbose_name=_("Delivery city"),
    )
    delivery_postal_code = models.CharField(
        max_length=20,
        blank=True,
        verbose_name=_("Delivery postal code"),
    )
    delivery_address_line = models.CharField(
        max_length=255,
        verbose_name=_("Delivery address"),
    )
    delivery_apartment = models.CharField(
        max_length=50,
        blank=True,
        verbose_name=_("Delivery apartment"),
    )

    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name=_("Subtotal"),
    )
    product_discount_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name=_("Product discount total"),
    )
    order_discount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name=_("Order discount"),
    )
    promotion_discount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name=_("Promotion discount"),
    )
    total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name=_("Total"),
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created at"),
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated at"),
    )

    class Meta:
        verbose_name = _("Order")
        verbose_name_plural = _("Orders")
        constraints = (
            models.CheckConstraint(
                condition=Q(subtotal__gte=0),
                name="ck_order_subtotal_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(product_discount_total__gte=0),
                name="ck_order_product_discount_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(order_discount__gte=0),
                name="ck_order_order_discount_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(promotion_discount__gte=0),
                name="ck_order_promotion_discount_nonnegative",
            ),
            models.CheckConstraint(
                condition=(
                    Q(order_discount__gte=0)
                    & Q(promotion_discount__gte=0)
                    & Q(
                        order_discount__lte=(
                            models.F("subtotal") - models.F("promotion_discount")
                        )
                    )
                ),
                name="ck_order_final_discount_lte_subtotal",
            ),
            models.CheckConstraint(
                condition=Q(total__gte=0),
                name="ck_order_total_nonnegative",
            ),
        )

    def __str__(self):
        return gettext("Order %(number)s") % {"number": self.number}

    @staticmethod
    def number_from_business_code(business_code, order_date=None):
        counter = business_code.rsplit("-", 1)[-1]
        order_date = order_date or timezone.localdate()
        return f"SmEl-{order_date:%Y%m%d}-{counter}"

    def save(self, *args, **kwargs):
        if not self.ord_code:
            from apps.catalog.services.codes import generate_code

            self.ord_code = generate_code(type(self), "ord_code")
        if not self.number:
            self.number = self.number_from_business_code(self.ord_code)
        return super().save(*args, **kwargs)


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name=_("Order"),
    )
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.PROTECT,
        related_name="order_items",
        verbose_name=_("Product"),
    )

    article = models.CharField(
        max_length=100,
        verbose_name=_("Article"),
    )
    product_name = models.CharField(
        max_length=255,
        verbose_name=_("Product name"),
    )
    quantity = models.PositiveIntegerField(verbose_name=_("Quantity"))
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name=_("Unit price"),
    )
    discount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name=_("Discount"),
    )
    total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name=_("Total"),
    )

    class Meta:
        verbose_name = _("Order item")
        verbose_name_plural = _("Order items")
        constraints = (
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="ck_order_item_quantity_positive",
            ),
            models.CheckConstraint(
                condition=Q(unit_price__gt=0),
                name="ck_order_item_unit_price_positive",
            ),
            models.CheckConstraint(
                condition=Q(discount__gte=0),
                name="ck_order_item_discount_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(total__gte=0),
                name="ck_order_item_total_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(discount__lte=models.F("unit_price")),
                name="ck_order_item_discount_lte_unit_price",
            ),
            models.UniqueConstraint(
                fields=("order", "product"),
                name="uq_order_item_order_product",
            ),
        )

    def __str__(self):
        return gettext("Order %(number)s — %(product)s × %(quantity)s") % {
            "number": self.order.number,
            "product": self.product_name,
            "quantity": self.quantity,
        }
