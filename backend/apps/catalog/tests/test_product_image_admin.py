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
