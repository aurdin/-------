from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import models
from django.test import SimpleTestCase

from apps.catalog.models import Product, ProductImage
from apps.catalog.serializers import ProductImageSerializer


class ProductImageTests(SimpleTestCase):
    def test_product_images_are_a_separate_unbounded_relation(self):
        product_fields = {field.name for field in Product._meta.fields}
        self.assertNotIn("product_image_1", product_fields)
        self.assertNotIn("product_image_2", product_fields)
        self.assertNotIn("product_image_3", product_fields)
        self.assertEqual(
            ProductImage._meta.get_field("product").remote_field.related_name,
            "images",
        )
        self.assertIsInstance(
            ProductImage._meta.get_field("position"),
            models.PositiveIntegerField,
        )

    def test_save_reuses_existing_file_instead_of_creating_duplicate(self):
        uploaded = SimpleUploadedFile(
            "duplicate.jpg", b"image", content_type="image/jpeg"
        )
        image = ProductImage(image=uploaded)
        field = ProductImage._meta.get_field("image")

        with (
            patch.object(field.storage, "exists", return_value=True),
            patch.object(models.Model, "save") as model_save,
        ):
            image.save()

        self.assertEqual(image.image.name, "duplicate.jpg")
        self.assertTrue(image.image._committed)
        model_save.assert_called_once()

    def test_serializer_returns_real_image_ids_in_display_order(self):
        first = ProductImage(
            id=24,
            image="products/second.jpg",
            position=2,
            status=False,
        )
        second = ProductImage(
            id=19,
            image="products/first.jpg",
            position=1,
        )
        data = ProductImageSerializer([second, first], many=True).data

        self.assertEqual(
            data,
            [
                {
                    "id": 19,
                    "image": "/media/first.jpg",
                    "status": True,
                },
                {
                    "id": 24,
                    "image": "/media/second.jpg",
                    "status": False,
                },
            ],
        )
