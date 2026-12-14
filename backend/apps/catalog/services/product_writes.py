"""Bulk-write helpers that keep generated product fields in sync."""

from collections.abc import Iterable
from typing import Any

from django.db import transaction
from django.db.models import QuerySet

from apps.catalog.models import Product


ALL_GENERATED_FIELDS = (
    Product.NAME_FIELDS
    + Product.DESCRIPTION_FIELDS
    + Product.CHARACTERISTICS_FIELDS
)


def generated_fields_for_changes(fields: Iterable[str]) -> tuple[str, ...]:
    changed_fields = set(fields)
    generated_fields = set()

    if changed_fields & Product.NAME_INPUT_FIELDS:
        generated_fields.update(Product.NAME_FIELDS)
    if changed_fields & Product.CLASSIFIER_FIELDS:
        generated_fields.update(Product.DESCRIPTION_FIELDS)

    return tuple(field for field in ALL_GENERATED_FIELDS if field in generated_fields)


def refresh_products_after_bulk_write(
    products: QuerySet[Product],
    changed_fields: Iterable[str] | None = None,
    *,
    created: bool = False,
) -> None:
    if created:
        generated_fields = ALL_GENERATED_FIELDS
    elif changed_fields is not None:
        generated_fields = generated_fields_for_changes(changed_fields)
    else:
        generated_fields = ()

    if generated_fields:
        Product.refresh_generated_fields(products, generated_fields)


def bulk_create_products(
    products: Iterable[Product],
    *,
    batch_size: int | None = None,
    using: str | None = None,
) -> list[Product]:
    product_list = list(products)
    manager = Product.objects.db_manager(using)
    with transaction.atomic(using=manager.db):
        created = manager.bulk_create(product_list, batch_size=batch_size)
        if created:
            refresh_products_after_bulk_write(
                manager.filter(pk__in=[product.pk for product in created]),
                created=True,
            )
    return created


def bulk_update_products(
    products: Iterable[Product],
    fields: Iterable[str],
    *,
    batch_size: int | None = None,
    using: str | None = None,
) -> int:
    product_list = list(products)
    changed_fields = tuple(fields)
    manager = Product.objects.db_manager(using)
    with transaction.atomic(using=manager.db):
        updated = manager.bulk_update(
            product_list,
            changed_fields,
            batch_size=batch_size,
        )
        if updated:
            refresh_products_after_bulk_write(
                manager.filter(pk__in=[product.pk for product in product_list]),
                changed_fields,
            )
    return updated


def update_products(
    products: QuerySet[Product],
    *,
    using: str | None = None,
    **values: Any,
) -> int:
    queryset = products.using(using) if using else products
    with transaction.atomic(using=queryset.db):
        product_ids = list(queryset.values_list("pk", flat=True))
        updated = queryset.update(**values)
        if updated:
            refresh_products_after_bulk_write(
                Product.objects.db_manager(queryset.db).filter(pk__in=product_ids),
                values,
            )
    return updated
