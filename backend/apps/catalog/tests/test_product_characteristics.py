from types import SimpleNamespace
from unittest.mock import Mock

from django.test import SimpleTestCase

from apps.catalog.services.product_characteristics import ProductCharacteristicsService


class ProductCharacteristicsServiceTests(SimpleTestCase):
    def build_product(self, items):
        product = Mock()
        product.pk = 1
        manager = Mock()
        queryset = Mock()
        queryset.select_related.return_value = queryset
        queryset.order_by.return_value = items
        manager.filter.return_value = queryset
        product.characteristics = manager
        return product

    def make_item(self, name, description, value, unit_symbol=None, status=True):
        unit = (
            SimpleNamespace(
                unt_symbol_ru=unit_symbol,
                unt_symbol_en=unit_symbol,
                unt_symbol_uk=unit_symbol,
            )
            if unit_symbol
            else None
        )
        characteristic = SimpleNamespace(
            chr_status=status,
            chr_name=name,
            chr_name_ru=name,
            chr_name_en=name,
            chr_name_uk=name,
            chr_description_ru=description,
            chr_description_en=description,
            chr_description_uk=description,
            chr_unit=unit,
        )
        return SimpleNamespace(
            characteristic=characteristic,
            unit=unit,
            value_type="text",
            value_text=value,
            value_number=None,
            value_boolean=None,
            value_reference_id=None,
            value_reference=None,
        )

    def test_builds_name_value_unit_and_description_on_separate_lines(self):
        product = self.build_product(
            [
                self.make_item("Номинальный ток", "Максимальная нагрузка", "16", "А"),
                self.make_item("Степень защиты", "Защита корпуса", "IP44"),
            ]
        )

        result = ProductCharacteristicsService.build(product, "ru")

        self.assertEqual(
            result,
            "Номинальный ток 16 А - Максимальная нагрузка\n"
            "Степень защиты IP44 - Защита корпуса",
        )

    def test_skips_inactive_empty_description_and_empty_value(self):
        product = self.build_product(
            [
                self.make_item("Неактивная", "Описание", "1", status=False),
                self.make_item("Пустое описание", "   ", "1"),
                self.make_item("Пустое значение", "Описание", ""),
            ]
        )

        result = ProductCharacteristicsService.build(product, "ru")

        self.assertEqual(result, "")

    def test_does_not_duplicate_unit_in_value(self):
        product = self.build_product(
            [
                self.make_item("Номинальный ток", "Максимальная нагрузка", "16 A", "A"),
            ]
        )

        result = ProductCharacteristicsService.build(product, "ru")

        self.assertEqual(result, "Номинальный ток 16 A - Максимальная нагрузка")
