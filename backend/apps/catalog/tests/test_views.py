from django.test import TestCase
from rest_framework.test import APITestCase

from apps.catalog.models import Product, ProductNameRule, ProductNameRuleComponent
from apps.directory.characteristics.models import Characteristic
from apps.directory.common.models import Category, Group, Type


class CatalogViewTests(APITestCase):
    def setUp(self):
        self.category = Category.objects.create(cat_name="Для дома")
        self.group = Group.objects.create(grp_name="Розетки")
        self.type = Type.objects.create(typ_name="Розетка")
        self.product = Product.objects.create(
            prd_article="TEST-001",
            category=self.category,
            group=self.group,
            type=self.type,
        )
        rule = ProductNameRule.objects.create(group=self.group)
        ProductNameRuleComponent.objects.create(
            rule=rule, component=ProductNameRuleComponent.COMPONENT_TYPE, position=1
        )

    def test_product_list_serializes_active_products(self):
        response = self.client.get("/api/products/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["article"], "TEST-001")
        self.assertEqual(response.data["results"][0]["name"], "Розетка")

    def test_product_list_filters_by_article_and_ignores_inactive(self):
        Product.objects.create(
            prd_article="HIDDEN-001",
            category=self.category,
            group=self.group,
            type=self.type,
            status=False,
        )
        response = self.client.get("/api/products/?article=TEST-001")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["article"] for item in response.data["results"]], ["TEST-001"])
        response = self.client.get("/api/products/?article=HIDDEN-001")
        self.assertEqual(response.data["count"], 0)

    def test_search_matches_article(self):
        response = self.client.get("/api/products/?search=TEST-001")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_characteristic_filter_returns_matching_product(self):
        characteristic = Characteristic.objects.create(
            chr_name="Материал",
            chr_value_type=Characteristic.VALUE_TYPE_TEXT,
        )
        self.product.characteristics.create(
            characteristic=characteristic, value_text="керамика"
        )
        response = self.client.get(
            f"/api/products/?characteristic={characteristic.id}:керамика"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_detail_returns_404_for_inactive_product(self):
        inactive = Product.objects.create(
            prd_article="HIDDEN-002",
            category=self.category,
            group=self.group,
            type=self.type,
            status=False,
        )
        response = self.client.get(f"/api/products/{inactive.pk}/")
        self.assertEqual(response.status_code, 404)

    def test_catalog_filters_only_include_active_product_references(self):
        response = self.client.get("/api/catalog/filters/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["categories"], [{"id": self.category.id, "name": "Для дома"}])
        self.assertEqual(response.data["groups"], [{"id": self.group.id, "name": "Розетки"}])
        self.assertEqual(response.data["types"], [{"id": self.type.id, "name": "Розетка"}])
