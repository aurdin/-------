from types import SimpleNamespace

from django.contrib import admin
from django.test import RequestFactory, SimpleTestCase

from apps.catalog.models import ProductImage


class ProductImageAdminTests(SimpleTestCase):
    def test_bulk_actions_are_available_and_rendered_above_empty_changelist(self):
        model_admin = admin.site._registry[ProductImage]
        request = RequestFactory().get("/admin/catalog/productimage/")
        request.user = SimpleNamespace(
            is_active=True,
            is_staff=True,
            is_superuser=True,
            has_perm=lambda _permission: True,
        )

        actions = model_admin.get_actions(request)

        self.assertTrue(
            {
                "action_export_to_excel",
                "action_import_from_excel",
                "action_truncate_table",
            }.issubset(actions)
        )
        self.assertTrue(model_admin.actions_on_top)
        self.assertFalse(model_admin.actions_on_bottom)
        self.assertEqual(
            model_admin.change_list_template,
            "admin/common/directory/change_list.html",
        )

    def test_preview_exists_in_admin_tables_and_inlines(self):
        from apps.catalog.models import Product

        product_admin = admin.site._registry[Product]
        image_admin = admin.site._registry[ProductImage]

        self.assertIn("photo_preview", product_admin.list_display)
        self.assertIn("image_preview", image_admin.list_display)
        self.assertIn("code_link", product_admin.list_display)
        self.assertIn("article_link", product_admin.list_display)
        self.assertEqual(
            product_admin.list_display_links,
            ("code_link", "article_link"),
        )

        inline = next(
            inline
            for inline in product_admin.inlines
            if getattr(inline, "model", None) is ProductImage
        )
        self.assertIn("image_preview", inline.fields)
        self.assertIn("image_preview", inline.readonly_fields)
