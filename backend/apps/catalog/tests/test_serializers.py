from django.test import TestCase
from django.utils.translation import override

from apps.catalog.models import Product, ProductNameRule, ProductNameRuleComponent
from apps.catalog.serializers import ProductSerializer
from apps.directory.characteristics.models import Characteristic, Unit
from apps.directory.common.models import Category, Group, Type, TypeModel


class ProductSerializerTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(cat_name="Для дома")
        self.group = Group.objects.create(grp_name="Розетки")
        self.type = Type.objects.create(typ_name="Розетка")
        self.model = TypeModel.objects.create(mdl_name="Valena")
        self.product = Product.objects.create(
            prd_article="TEST-001",
            category=self.category,
            group=self.group,
            type=self.type,
            type_model=self.model,
        )
        rule = ProductNameRule.objects.create(group=self.group)
        ProductNameRuleComponent.objects.create(
            rule=rule, component=ProductNameRuleComponent.COMPONENT_TYPE, position=1
        )
        ProductNameRuleComponent.objects.create(
            rule=rule, component=ProductNameRuleComponent.COMPONENT_MODEL, position=2
        )

    def test_serializer_returns_current_product_fields_and_references(self):
        Product.objects.filter(pk=self.product.pk).update(prd_name_ru="Розетка Valena")
        self.product.refresh_from_db()
        with override("ru"):
            data = ProductSerializer(self.product).data

        self.assertEqual(data["article"], "TEST-001")
        self.assertEqual(data["name"], "Розетка Valena")
        self.assertEqual(data["category"], {"id": self.category.id, "name": "Для дома"})
        self.assertEqual(data["group"], {"id": self.group.id, "name": "Розетки"})
        self.assertEqual(data["type"], {"id": self.type.id, "name": "Розетка"})
        self.assertEqual(data["model"], {"id": self.model.id, "name": "Valena"})
        self.assertTrue(data["status"])

    def test_serializer_returns_characteristic_values_and_unit(self):
        unit = Unit.objects.create(unt_name="Ампер", unt_symbol="А")
        characteristic = Characteristic.objects.create(
            chr_name="Ток",
            chr_value_type=Characteristic.VALUE_TYPE_NUMBER,
            chr_unit=unit,
        )
        self.product.characteristics.create(
            characteristic=characteristic, value_number=16
        )

        data = ProductSerializer(self.product).data
        self.assertEqual(
            data["characteristics"],
            [{
                "id": self.product.characteristics.get().id,
                "name": "Ток",
                "value_type": "number",
                "value": 16.0,
                "unit": "Ампер",
                "status": True,
            }],
        )

    def test_optional_references_are_null(self):
        self.product.type_model = None
        self.product.save(update_fields=["type_model"])
        data = ProductSerializer(self.product).data
        self.assertIsNone(data["model"])
        self.assertIsNone(data["brand"])
        self.assertIsNone(data["color"])\n