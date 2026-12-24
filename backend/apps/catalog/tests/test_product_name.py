from django.test import TestCase

from apps.catalog.models import Product, ProductNameRule, ProductNameRuleComponent
from apps.catalog.services.naming import ProductNameService
from apps.directory.common.models import Category, Group, Type, TypeModel


class ProductNameServiceTests(TestCase):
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
        self.rule = ProductNameRule.objects.create(group=self.group)

    def add_component(self, component, position):
        return ProductNameRuleComponent.objects.create(
            rule=self.rule, component=component, position=position
        )

    def test_group_rule_controls_name_and_order(self):
        self.add_component(ProductNameRuleComponent.COMPONENT_MODEL, 1)
        self.add_component(ProductNameRuleComponent.COMPONENT_TYPE, 2)
        self.assertEqual(ProductNameService.build(self.product), "Valena Розетка")

    def test_characteristic_can_be_used_as_name_component(self):
        from apps.directory.characteristics.models import Characteristic

        characteristic = Characteristic.objects.create(
            chr_name="Ток",
            chr_value_type=Characteristic.VALUE_TYPE_NUMBER,
        )
        ProductNameRuleComponent.objects.create(
            rule=self.rule, characteristic=characteristic, position=1
        )
        self.product.characteristics.create(
            characteristic=characteristic, value_number=16
        )
        self.assertEqual(ProductNameService.build(self.product), "16")

    def test_missing_rule_returns_fallback(self):
        self.rule.delete()
        self.product.refresh_from_db()
        self.assertEqual(
            ProductNameService.build(self.product), ProductNameService.NO_NAME
        )

    def test_missing_optional_component_is_skipped(self):
        self.add_component(ProductNameRuleComponent.COMPONENT_MODEL, 1)
        self.product.type_model = None
        self.assertEqual(ProductNameService.build(self.product), "")\n