from datetime import date
from unittest.mock import patch

from django.test import TestCase

from apps.orders.models import Order


class OrderNumberServiceTests(TestCase):
    def test_number_uses_business_code_counter(self):
        self.assertEqual(
            Order.number_from_business_code(
                "ord-000001",
                order_date=date(2026, 12, 22),
            ),
            "SmEl-20261222-000001",
        )

    def test_number_preserves_counters_longer_than_six_digits(self):
        self.assertEqual(
            Order.number_from_business_code(
                "ord-1000000",
                order_date=date(2026, 12, 22),
            ),
            "SmEl-20261222-1000000",
        )

    @patch("apps.catalog.services.codes.generate_code", return_value="ord-000007")
    @patch("django.db.models.Model.save", return_value=None)
    @patch("apps.orders.models.timezone.localdate", return_value=date(2026, 12, 22))
    def test_order_save_derives_number_from_business_code(
        self,
        _localdate,
        _save,
        generate_code,
    ):
        order = Order(number="")

        order.save()

        self.assertEqual(order.ord_code, "ord-000007")
        self.assertEqual(order.number, "SmEl-20261222-000007")
        generate_code.assert_called_once_with(Order, "ord_code")
