from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext, gettext_lazy as _


class CustomerProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="customer_profile",
        verbose_name=_("User"),
    )
    first_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name=_("First name"),
    )
    last_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name=_("Last name"),
    )
    middle_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name=_("Middle name"),
    )
    phone = models.CharField(
        max_length=30,
        blank=True,
        verbose_name=_("Phone"),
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
        verbose_name = _("Registered customer")
        verbose_name_plural = _("Registered customers")

    def __str__(self):
        return gettext("Customer profile #%(id)s — %(username)s") % {
            "id": self.pk,
            "username": self.user.username,
        }


class CustomerAddress(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="customer_addresses",
        verbose_name=_("User"),
    )
    title = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("Address title"),
    )
    first_name = models.CharField(
        max_length=150,
        verbose_name=_("First name"),
    )
    last_name = models.CharField(
        max_length=150,
        verbose_name=_("Last name"),
    )
    middle_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name=_("Middle name"),
    )
    phone = models.CharField(
        max_length=30,
        verbose_name=_("Phone"),
    )
    country = models.CharField(
        max_length=100,
        verbose_name=_("Country"),
    )
    region = models.CharField(
        max_length=150,
        blank=True,
        verbose_name=_("Region"),
    )
    city = models.CharField(
        max_length=150,
        verbose_name=_("City"),
    )
    postal_code = models.CharField(
        max_length=20,
        blank=True,
        verbose_name=_("Postal code"),
    )
    address_line = models.CharField(
        max_length=255,
        verbose_name=_("Address"),
    )
    apartment = models.CharField(
        max_length=50,
        blank=True,
        verbose_name=_("Apartment"),
    )
    is_default = models.BooleanField(
        default=False,
        verbose_name=_("Default address"),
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
        ordering = ("-is_default", "-created_at")
        constraints = (
            models.UniqueConstraint(
                fields=("user",),
                condition=Q(is_default=True),
                name="uq_customer_default_address",
            ),
        )

    @classmethod
    def unset_default_for_user(cls, user, exclude_pk=None):
        queryset = cls.objects.filter(user=user, is_default=True)
        if exclude_pk is not None:
            queryset = queryset.exclude(pk=exclude_pk)
        queryset.update(is_default=False)

    def mark_as_default(self):
        self.__class__.unset_default_for_user(self.user, exclude_pk=self.pk)
        self.is_default = True
        self.save(update_fields=["is_default", "updated_at"])

    def __str__(self):
        if self.title:
            return gettext("%(title)s — %(username)s") % {
                "title": self.title,
                "username": self.user.username,
            }

        return gettext("Customer address #%(id)s — %(username)s") % {
            "id": self.pk,
            "username": self.user.username,
        }
