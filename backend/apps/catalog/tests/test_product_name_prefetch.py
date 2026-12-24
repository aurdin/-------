from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from apps.catalog.models import Product
from apps.catalog.services.naming import ProductNameService


class ProductNamePrefetchTests(SimpleTestCase):
    def test_build_uses_prefetched_rule_components(self):
        rule = SimpleNamespace(_ordered_name_components=[])
        product = SimpleNamespace(
            group_id=1,
            group=SimpleNamespace(product_name_rule=rule),
        )

        self.assertEqual(ProductNameService.build(product), ProductNameService.NO_NAME)

    def test_characteristic_lookup_uses_prefetched_rows(self):
        item = SimpleNamespace(
            characteristic_id=7,
            status=True,
            value_type="text",
            value_text=" Prefetched value ",
            value_number=None,
            value_boolean=None,
            value_reference_id=None,
            value_reference=None,
            unit=None,
            characteristic=SimpleNamespace(chr_unit=None),
        )
        characteristics = Mock()
        characteristics.filter.side_effect = AssertionError(
            "Prefetched characteristic should avoid another query."
        )
        product = SimpleNamespace(
            pk=1,
            characteristics=characteristics,
            _prefetched_objects_cache={"characteristics": [item]},
        )

        value = ProductNameService.characteristic_value(product, 7, "en")

        self.assertEqual(value, "Prefetched value")
        characteristics.filter.assert_not_called()

    def test_characteristic_value_excludes_unit_from_product_name(self):
        item = SimpleNamespace(
            characteristic_id=7,
            status=True,
            value_type="number",
            value_text=None,
            value_number=230,
            value_boolean=None,
            value_reference_id=None,
            value_reference=None,
            unit=SimpleNamespace(
                unt_symbol_en="V",
                unt_symbol="В",
            ),
            characteristic=SimpleNamespace(chr_unit=None),
        )

        value = ProductNameService.characteristic_values_for_item(
            item,
            "ru",
            include_unit=False,
        )

        self.assertEqual(value, "230")

    @patch("django.db.models.query.QuerySet.bulk_update")
    def test_name_refresh_prefetches_rule_components_and_characteristics(
        self, bulk_update
    ):
        product = Product(pk=1, prd_code="prd-000001")
        product.populate_generated_fields = Mock()
        queryset = Mock()
        selected = Mock()
        queryset.select_related.return_value = selected
        selected.prefetch_related.return_value = selected
        selected.iterator.return_value = iter((product,))

        Product.refresh_generated_fields(
            queryset,
            Product.NAME_FIELDS,
            batch_size=10,
        )

        prefetches = selected.prefetch_related.call_args.args
        self.assertEqual(
            [prefetch.prefetch_through for prefetch in prefetches],
            [
                "group__product_name_rule__components",
                "characteristics",
            ],
        )
        product.populate_generated_fields.assert_called_once_with(Product.NAME_FIELDS)
        bulk_update.assert_called_once()
