from unittest.mock import Mock, patch

from django.db.utils import NotSupportedError
from django.test import SimpleTestCase

from apps.catalog.models import Product
from apps.catalog.services.codes import generate_code


class GenerateCodeTests(SimpleTestCase):
    @patch("apps.catalog.services.codes.connection")
    def test_uses_postgresql_sequence(self, connection_mock):
        connection_mock.vendor = "postgresql"
        cursor = Mock()
        cursor.fetchone.return_value = (12,)
        connection_mock.cursor.return_value.__enter__.return_value = cursor

        code = generate_code(Product, "prd_code", "prd")

        self.assertEqual(code, "prd-000012")
        cursor.execute.assert_called_once_with(
            "SELECT nextval(%s::regclass)",
            ["catalog_product_prd_code_seq"],
        )

    @patch("apps.catalog.services.codes.connection")
    def test_rejects_non_postgresql_database(self, connection_mock):
        connection_mock.vendor = "sqlite"

        with self.assertRaises(NotSupportedError):
            generate_code(Product, "prd_code", "prd")

        connection_mock.cursor.assert_not_called()
