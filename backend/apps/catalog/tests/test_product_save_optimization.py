from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from apps.catalog.models import Product


class ProductSaveOptimizationTests(SimpleTestCase):
    @patch.object(Product._base_manager, "db_manager")
    def test_refresh_generated_fields_saves_in_batches(self, db_manager):
        products = [Product(prd_code=f"prd-{index:06d}") for index in range(3)]
        for product in products:
            product.populate_generated_fields = Mock()

        database_manager = Mock()
        db_manager.return_value = database_manager
        bulk_update = database_manager.bulk_update
        queryset = Mock()
        queryset.select_related.return_value.iterator.return_value = iter(products)

        with patch(
            "apps.catalog.services.descriptions.ProductDescriptionService.get_classifiers",
            return_value=(),
        ) as get_classifiers:
            Product.refresh_generated_fields(
                queryset,
                Product.DESCRIPTION_FIELDS,
                batch_size=2,
            )

        get_classifiers.assert_called_once_with()
        self.assertEqual(bulk_update.call_count, 2)
        bulk_update.assert_any_call(
            products[:2],
            Product.DESCRIPTION_FIELDS,
            batch_size=2,
        )
        bulk_update.assert_any_call(
            products[2:],
            Product.DESCRIPTION_FIELDS,
            batch_size=2,
        )
        for product in products:
            product.populate_generated_fields.assert_called_once_with(
                Product.DESCRIPTION_FIELDS, ()
            )

    @patch("django.db.models.Model.save")
    @patch(
        "apps.catalog.services.product_characteristics.ProductCharacteristicsService.populate"
    )
    @patch("apps.catalog.services.descriptions.ProductDescriptionService.populate")
    @patch("apps.catalog.services.naming.ProductNameService.populate")
    def test_unrelated_partial_update_skips_generated_fields(
        self,
        populate_name,
        populate_description,
        populate_characteristics,
        model_save,
    ):
        product = Product(prd_code="prd-000001")

        product.save(update_fields=("status",))

        populate_name.assert_not_called()
        populate_description.assert_not_called()
        populate_characteristics.assert_not_called()
        model_save.assert_called_once()
        self.assertEqual(model_save.call_args.kwargs["update_fields"], ("status",))

    @patch("django.db.models.Model.save")
    @patch(
        "apps.catalog.services.product_characteristics.ProductCharacteristicsService.populate"
    )
    @patch("apps.catalog.services.descriptions.ProductDescriptionService.populate")
    @patch("apps.catalog.services.naming.ProductNameService.populate")
    def test_unrelated_full_update_skips_generated_fields(
        self,
        populate_name,
        populate_description,
        populate_characteristics,
        model_save,
    ):
        product = Product(pk=1, prd_code="prd-000001")
        product._state.adding = False
        product._generated_snapshot = {
            field: getattr(product, field) for field in Product.SNAPSHOT_FIELDS
        }
        product.status = False

        product.save()

        populate_name.assert_not_called()
        populate_description.assert_not_called()
        populate_characteristics.assert_not_called()
        model_save.assert_called_once()

    @patch("django.db.models.Model.save")
    @patch(
        "apps.catalog.services.product_characteristics.ProductCharacteristicsService.populate"
    )
    @patch("apps.catalog.services.descriptions.ProductDescriptionService.populate")
    @patch("apps.catalog.services.naming.ProductNameService.populate")
    def test_classifier_full_update_rebuilds_dependent_fields(
        self,
        populate_name,
        populate_description,
        populate_characteristics,
        model_save,
    ):
        product = Product(pk=1, prd_code="prd-000001", group_id=1)
        product._state.adding = False
        product._generated_snapshot = {
            field: getattr(product, field) for field in Product.SNAPSHOT_FIELDS
        }
        product.group_id = 2

        product.save()

        populate_name.assert_called_once_with(product)
        populate_description.assert_called_once_with(product)
        populate_characteristics.assert_not_called()
        model_save.assert_called_once()

    @patch("django.db.models.Model.save")
    @patch(
        "apps.catalog.services.product_characteristics.ProductCharacteristicsService.populate"
    )
    @patch("apps.catalog.services.descriptions.ProductDescriptionService.populate")
    @patch("apps.catalog.services.naming.ProductNameService.populate")
    def test_classifier_update_rebuilds_only_affected_fields(
        self,
        populate_name,
        populate_description,
        populate_characteristics,
        model_save,
    ):
        product = Product(prd_code="prd-000001")

        product.save(update_fields=("category",))

        populate_name.assert_not_called()
        populate_description.assert_called_once_with(product)
        populate_characteristics.assert_not_called()
        saved_fields = set(model_save.call_args.kwargs["update_fields"])
        self.assertTrue(set(Product.DESCRIPTION_FIELDS).issubset(saved_fields))

    @patch("django.db.models.Model.save")
    @patch(
        "apps.catalog.services.product_characteristics.ProductCharacteristicsService.populate"
    )
    @patch("apps.catalog.services.descriptions.ProductDescriptionService.populate")
    @patch("apps.catalog.services.naming.ProductNameService.populate")
    def test_generated_characteristic_update_skips_description(
        self,
        populate_name,
        populate_description,
        populate_characteristics,
        model_save,
    ):
        product = Product(prd_code="prd-000001")

        product.save(
            update_fields=(
                *Product.NAME_FIELDS,
                *Product.CHARACTERISTICS_FIELDS,
            )
        )

        populate_name.assert_called_once_with(product)
        populate_description.assert_not_called()
        populate_characteristics.assert_called_once_with(product)
        model_save.assert_called_once()
