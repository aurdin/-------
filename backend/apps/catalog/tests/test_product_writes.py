from contextlib import nullcontext
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from apps.catalog.models import Product
from apps.catalog.services.product_writes import (
    bulk_create_products,
    bulk_update_products,
    generated_fields_for_changes,
    update_products,
)


class ProductBulkWriteTests(SimpleTestCase):
    def test_classifier_field_maps_to_dependent_generated_fields(self):
        self.assertEqual(
            generated_fields_for_changes(("category",)),
            Product.DESCRIPTION_FIELDS,
        )
        self.assertEqual(
            generated_fields_for_changes(("group_id",)),
            Product.NAME_FIELDS + Product.DESCRIPTION_FIELDS,
        )
        self.assertEqual(generated_fields_for_changes(("status",)), ())

    @patch("apps.catalog.services.product_writes.refresh_products_after_bulk_write")
    @patch("apps.catalog.services.product_writes.Product.objects")
    @patch("apps.catalog.services.product_writes.transaction.atomic")
    def test_bulk_create_refreshes_all_generated_fields(
        self, atomic, manager, refresh_products
    ):
        atomic.return_value = nullcontext()
        products = [Product(pk=11), Product(pk=12)]
        manager.db_manager.return_value.bulk_create.return_value = products

        result = bulk_create_products(products, batch_size=25)

        self.assertEqual(result, products)
        manager.db_manager.return_value.bulk_create.assert_called_once_with(
            products,
            batch_size=25,
        )
        manager.db_manager.return_value.filter.assert_called_once_with(
            pk__in=[11, 12]
        )
        refresh_products.assert_called_once_with(
            manager.db_manager.return_value.filter.return_value,
            created=True,
        )

    @patch("apps.catalog.services.product_writes.refresh_products_after_bulk_write")
    @patch("apps.catalog.services.product_writes.Product.objects")
    @patch("apps.catalog.services.product_writes.transaction.atomic")
    def test_bulk_update_refreshes_dependent_fields(
        self, atomic, manager, refresh_products
    ):
        atomic.return_value = nullcontext()
        products = [Product(pk=11)]
        manager.db_manager.return_value.bulk_update.return_value = 1

        result = bulk_update_products(products, ("group",), batch_size=25)

        self.assertEqual(result, 1)
        manager.db_manager.return_value.bulk_update.assert_called_once_with(
            products,
            ("group",),
            batch_size=25,
        )
        refresh_products.assert_called_once_with(
            manager.db_manager.return_value.filter.return_value,
            ("group",),
        )

    @patch("apps.catalog.services.product_writes.refresh_products_after_bulk_write")
    @patch("apps.catalog.services.product_writes.transaction.atomic")
    def test_queryset_update_refreshes_matching_products(self, atomic, refresh_products):
        atomic.return_value = nullcontext()
        queryset = Mock()
        queryset.db = "default"
        queryset.values_list.return_value = [11, 12]
        queryset.update.return_value = 2

        result = update_products(queryset, category_id=4)

        self.assertEqual(result, 2)
        queryset.update.assert_called_once_with(category_id=4)
        refresh_products.assert_called_once()
        self.assertEqual(
            refresh_products.call_args.args[1],
            {"category_id": 4},
        )
