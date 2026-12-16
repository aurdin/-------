from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.contrib import admin
from django.test import RequestFactory, SimpleTestCase, TestCase

from apps.catalog.models import (
    Product,
    ProductDescriptionRule,
    ProductDescriptionRuleComponent,
)
from apps.catalog.admin import ProductDescriptionRuleComponentInline
from apps.catalog.services.descriptions import ProductDescriptionService


class ProductDescriptionRuleTests(TestCase):
    def test_migration_seeds_the_existing_source_order(self):
        rule = ProductDescriptionRule.objects.get(rule_key="default")

        self.assertEqual(
            list(
                rule.components.order_by("position").values_list(
                    "classifier", flat=True
                )
            ),
            [
                "category",
                "group",
                "type",
                "type_model",
                "execution",
                "protection_degree",
                "color",
                "supply_variant",
                "brand",
                "series",
            ],
        )

    def test_generated_description_uses_configured_order(self):
        rule = ProductDescriptionRule.objects.get(rule_key="default")
        category = rule.components.get(classifier="category")
        group = rule.components.get(classifier="group")
        category.position, group.position = group.position, category.position
        ProductDescriptionRuleComponent.objects.bulk_update(
            (category, group),
            ("position",),
        )

        product = SimpleNamespace(
            category_id=1,
            category=SimpleNamespace(cat_description_ru="Описание категории"),
            group_id=1,
            group=SimpleNamespace(grp_description_ru="Описание группы"),
        )

        self.assertEqual(
            ProductDescriptionService.build(product, "ru"),
            "    Описание группы\n    Описание категории",
        )

    def test_admin_inline_saves_a_reordered_source_sequence(self):
        rule = ProductDescriptionRule.objects.get(rule_key="default")
        request = RequestFactory().get("/admin/")
        request.user = SimpleNamespace(has_perm=lambda _permission: True)
        inline = ProductDescriptionRuleComponentInline(
            ProductDescriptionRule, admin.site
        )
        formset_class = inline.get_formset(request, rule)
        initial_formset = formset_class(instance=rule)
        prefix = initial_formset.prefix
        rows = list(rule.components.order_by("position"))
        data = {
            f"{prefix}-TOTAL_FORMS": str(len(rows)),
            f"{prefix}-INITIAL_FORMS": str(len(rows)),
            f"{prefix}-MIN_NUM_FORMS": str(len(rows)),
            f"{prefix}-MAX_NUM_FORMS": str(len(rows)),
        }
        for index, row in enumerate(rows):
            data[f"{prefix}-{index}-id"] = str(row.pk)
            data[f"{prefix}-{index}-position"] = str(index + 1)
        data[f"{prefix}-0-position"] = "2"
        data[f"{prefix}-1-position"] = "1"

        formset = formset_class(data=data, instance=rule, prefix=prefix)
        self.assertTrue(formset.is_valid(), formset.errors)
        formset.save()

        self.assertEqual(
            list(
                rule.components.order_by("position").values_list(
                    "classifier", flat=True
                )
            )[:2],
            ["group", "category"],
        )


class ProductDescriptionRuleAdminTests(SimpleTestCase):
    def test_admin_exposes_order_only_for_the_global_rule(self):
        model_admin = admin.site._registry[ProductDescriptionRule]
        inline = model_admin.inlines[0]
        request = RequestFactory().get("/admin/catalog/productdescriptionrule/")

        self.assertFalse(model_admin.has_add_permission(request))
        self.assertFalse(model_admin.has_delete_permission(request))
        self.assertEqual(inline.fields, ("position", "classifier"))
        self.assertIn("classifier", inline.readonly_fields)
        self.assertFalse(inline.can_delete)

    @patch("apps.catalog.admin.Product.refresh_generated_fields")
    def test_saving_a_reordered_rule_rebuilds_product_descriptions(
        self, refresh_generated_fields
    ):
        model_admin = admin.site._registry[ProductDescriptionRule]
        request = RequestFactory().post(
            "/admin/catalog/productdescriptionrule/1/change/"
        )
        form = Mock()
        formset = SimpleNamespace(
            model=ProductDescriptionRuleComponent,
            has_changed=lambda: True,
        )

        with patch.object(model_admin, "save_formset"):
            model_admin.save_related(request, form, [formset], change=True)

        refresh_generated_fields.assert_called_once()
        queryset, fields = refresh_generated_fields.call_args.args
        self.assertIs(queryset.model, Product)
        self.assertEqual(fields, Product.DESCRIPTION_FIELDS)
