"""Cart and cart item models."""

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext, gettext_lazy as _


class CartStatus(models.TextChoices):
    FREE = "free", _("Free")
    BUSY = "busy", _("Busy")


class Cart(models.Model):
    """A cart owned by a customer, a guest session, or available for reuse."""

    cart_code = models.CharField(
        _("Business code"),
        max_length=20,
        unique=True,
        editable=False,
    )
    customer = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cart",
        verbose_name=_("Customer"),
    )
    session_key = models.CharField(
        max_length=40,
        null=True,
        blank=True,
        unique=True,
        verbose_name=_("Session key"),
    )
    status = models.CharField(
        max_length=10,
        choices=CartStatus.choices,
        default=CartStatus.BUSY,
        verbose_name=_("Status"),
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
        verbose_name = _("Cart")
        verbose_name_plural = _("Carts")
        constraints = [
            models.CheckConstraint(
                condition=Q(
                    status=CartStatus.FREE,
                    customer__isnull=True,
                    session_key__isnull=True,
                )
                | (
                    Q(status=CartStatus.BUSY)
                    & (
                        Q(customer__isnull=True, session_key__isnull=False)
                        | Q(customer__isnull=False, session_key__isnull=True)
                    )
                ),
                name="ck_cart_state",
            ),
        ]

    def __str__(self) -> str:
        if self.customer_id:
            return gettext("Cart #%(id)s — customer %(customer_id)s") % {
                "id": self.pk,
                "customer_id": self.customer_id,
            }
        if self.session_key:
            return gettext("Cart #%(id)s — session %(session_key)s") % {
                "id": self.pk,
                "session_key": self.session_key,
            }
        return gettext("Cart #%(id)s — free") % {"id": self.pk}

    def save(self, *args, **kwargs):
        if not self.cart_code:
            from apps.catalog.services.codes import generate_code

            self.cart_code = generate_code(type(self), "cart_code")
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = set(kwargs["update_fields"]) | {"cart_code"}
        return super().save(*args, **kwargs)


class CartItem(models.Model):
    cartitem_code = models.CharField(
        _("Business code"),
        max_length=20,
        unique=True,
        editable=False,
    )
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name=_("Cart"),
    )
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.PROTECT,
        related_name="cart_items",
        verbose_name=_("Product"),
    )
    quantity = models.PositiveIntegerField(verbose_name=_("Quantity"))
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created at"),
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated at"),
    )

    class Meta:
        verbose_name = _("Cart item")
        verbose_name_plural = _("Cart items")
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=["cart", "product"],
                name="uq_cart_item_cart_product",
            ),
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="ck_cart_item_quantity_positive",
            ),
        ]

    def __str__(self):
        return gettext("Cart #%(cart_id)s — Product #%(product_id)s × %(quantity)s") % {
            "cart_id": self.cart_id,
            "product_id": self.product_id,
            "quantity": self.quantity,
        }

    def save(self, *args, **kwargs):
        if not self.cartitem_code:
            from apps.catalog.services.codes import generate_code

            self.cartitem_code = generate_code(type(self), "cartitem_code")
        return super().save(*args, **kwargs)
