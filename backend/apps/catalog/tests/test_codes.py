from unittest.mock import Mock, patch

from django.core.exceptions import FieldDoesNotExist
from django.db.utils import NotSupportedError
from django.test import SimpleTestCase

from apps.catalog.models import Product
from apps.catalog.services.codes import generate_code, reset_code_sequence


class GenerateCodeTests(SimpleTestCase):
    @patch("apps.catalog.services.codes.connection")
    def test_uses_postgresql_sequence(self, connection_mock):
        connection_mock.vendor = "postgresql"
        cursor = Mock()
        cursor.fetchone.return_value = (12,)
        connection_mock.cursor.return_value.__enter__.return_value = cursor

        code = generate_code(Product, "prd_code")

        self.assertEqual(code, "prd-000012")
        cursor.execute.assert_called_once_with(
            "SELECT nextval(%s::regclass)",
            ["catalog_product_prd_code_seq"],
        )

    @patch("apps.catalog.services.codes.connection")
    def test_reset_sequence_starts_at_one(self, connection_mock):
        connection_mock.vendor = "postgresql"
        cursor = Mock()
        connection_mock.cursor.return_value.__enter__.return_value = cursor

        reset_code_sequence(Product, "prd_code")

        cursor.execute.assert_called_once_with(
            "SELECT setval(%s::regclass, %s, false)",
            ["catalog_product_prd_code_seq", 1],
        )

    @patch("apps.catalog.services.codes.connection")
    def test_reset_sequence_is_ignored_for_non_postgresql_database(
        self, connection_mock
    ):
        connection_mock.vendor = "sqlite"

        reset_code_sequence(Product, "prd_code")

        connection_mock.cursor.assert_not_called()

    @patch("apps.catalog.services.codes.connection")
    def test_rejects_non_postgresql_database(self, connection_mock):
        connection_mock.vendor = "sqlite"

        with self.assertRaises(NotSupportedError):
            generate_code(Product, "prd_code")

        connection_mock.cursor.assert_not_called()

    def test_rejects_unknown_model_field(self):
        with self.assertRaises(FieldDoesNotExist):
            generate_code(Product, "missing_code")
