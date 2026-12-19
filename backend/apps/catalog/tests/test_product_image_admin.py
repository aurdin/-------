from contextlib import nullcontext
from types import SimpleNamespace
from io import BytesIO
from unittest.mock import patch

from django.contrib import admin
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, SimpleTestCase
from openpyxl import load_workbook

from apps.catalog.admin import image_preview
from apps.catalog.models import Product, ProductImage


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

    def test_preview_resolves_media_file_by_basename_when_path_is_stale(self):
        image = SimpleNamespace(name="photos/69580")

        with (
            patch("apps.catalog.admin.default_storage.exists", return_value=False),
            patch(
                "apps.catalog.admin.default_storage.listdir",
                return_value=([], ["69580.jpeg"]),
            ),
            patch(
                "apps.catalog.admin.default_storage.url",
                return_value="/media/69580.jpeg",
            ),
        ):
            preview = image_preview(image)

        self.assertIn('src="/media/69580.jpeg"', str(preview))

    def test_preview_is_placeholder_when_media_file_is_missing(self):
        image = SimpleNamespace(name="photos/missing-image")

        with (
            patch("apps.catalog.admin.default_storage.exists", return_value=False),
            patch("apps.catalog.admin.default_storage.listdir", return_value=([], [])),
        ):
            preview = image_preview(image)

        self.assertEqual(preview, "—")

    def test_refresh_action_only_updates_computed_product_fields(self):
        from unittest.mock import Mock

        product_admin = admin.site._registry[Product]
        queryset = Mock()
        queryset.count.return_value = 2
        request = RequestFactory().post("/admin/catalog/product/")

        with (
            patch.object(Product, "refresh_generated_fields") as refresh,
            patch.object(product_admin, "message_user"),
        ):
            product_admin.refresh_selected_products(request, queryset)

        refresh.assert_called_once_with(
            queryset,
            Product.NAME_FIELDS
            + Product.DESCRIPTION_FIELDS
            + Product.CHARACTERISTICS_FIELDS,
        )
        self.assertIn("refresh_selected_products", product_admin.actions)

    def test_export_uses_product_code_and_expected_columns(self):
        image = SimpleNamespace(
            pk=12,
            product=SimpleNamespace(prd_article="80251"),
            image=SimpleNamespace(name="photos/12.jpg"),
            position=2,
            status=False,
        )
        queryset = SimpleNamespace(order_by=lambda *_args: [image])
        model_admin = admin.site._registry[ProductImage]

        with patch.object(
            ProductImage.objects,
            "select_related",
            return_value=queryset,
        ):
            response = model_admin.export_to_excel(RequestFactory().get("/"))

        worksheet = load_workbook(BytesIO(response.content), read_only=True).active
        rows = list(worksheet.values)
        self.assertEqual(
            rows,
            [
                ("id", "product_value", "image", "position", "status"),
                (12, "80251", "photos/12.jpg", 2, False),
            ],
        )

    def test_import_creates_image_from_product_article(self):
        model_admin = admin.site._registry[ProductImage]
        product = Product(prd_code="prd-000004", prd_article="80251")
        row = {
            "row_number": 2,
            "values": {
                "id": None,
                "product_value": 80251,
                "image": "photos/12.jpg",
                "position": 2,
                "status": False,
            },
        }

        with (
            patch(
                "apps.catalog.admin.Product.objects.filter",
                side_effect=[
                    SimpleNamespace(first=lambda: None),
                    SimpleNamespace(first=lambda: product),
                ],
            ) as find_product,
            patch(
                "apps.catalog.admin.transaction.atomic",
                return_value=nullcontext(),
            ),
            patch.object(ProductImage, "full_clean"),
            patch.object(ProductImage, "save", autospec=True) as save_image,
        ):
            find_product.return_value.first.return_value = product
            created, updated = model_admin._import_rows([row])

        image = save_image.call_args.args[0]
        self.assertEqual((created, updated), (1, 0))
        self.assertEqual(image.product, product)
        self.assertEqual(image.image.name, "photos/12.jpg")
        self.assertEqual(image.position, 2)
        self.assertFalse(image.status)
        self.assertEqual(
            find_product.call_args_list[1].kwargs,
            {"prd_article": "80251"},
        )

    def test_import_route_skips_generic_two_foreign_key_validation(self):
        model_admin = admin.site._registry[ProductImage]
        request = RequestFactory().post(
            "/admin/catalog/productimage/import/",
            {
                "file": SimpleUploadedFile("photos.xlsx", b"workbook"),
            },
        )

        with (
            patch(
                "apps.catalog.admin.DirectoryImportService.read_workbook",
                return_value=(list(model_admin.import_export_fields), [object()]),
            ),
            patch.object(model_admin, "_import_rows", return_value=(1, 0)),
            patch("apps.catalog.admin.messages.success"),
            patch(
                "apps.catalog.admin.DirectoryImportService.validate_headers"
            ) as validate_headers,
        ):
            response = model_admin.import_from_excel(request)

        self.assertEqual(response.status_code, 302)
        validate_headers.assert_not_called()
