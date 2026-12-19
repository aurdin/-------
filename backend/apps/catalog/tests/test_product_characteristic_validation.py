from unittest.mock import Mock, patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from apps.catalog.models import ProductCharacteristic, ProductNameRuleComponent


class ProductCharacteristicValidationTests(SimpleTestCase):
    def test_product_foreign_key_targets_article(self):
        product_field = ProductCharacteristic._meta.get_field("product")

        self.assertEqual(product_field.target_field.name, "prd_article")

    @patch("django.db.models.Model.save")
    def test_save_runs_validation_before_persisting(self, model_save):
        characteristic = ProductCharacteristic()
        characteristic.full_clean = Mock(
            side_effect=ValidationError({"value_text": "Invalid value."})
        )

        with self.assertRaises(ValidationError):
            characteristic.save()

        characteristic.full_clean.assert_called_once_with()
        model_save.assert_not_called()

    @patch("django.db.models.Model.save")
    def test_name_rule_component_save_runs_validation_before_persisting(
        self, model_save
    ):
        component = ProductNameRuleComponent()
        component.full_clean = Mock(
            side_effect=ValidationError({"component": "Invalid component."})
        )

        with self.assertRaises(ValidationError):
            component.save()

        component.full_clean.assert_called_once_with()
        model_save.assert_not_called()
