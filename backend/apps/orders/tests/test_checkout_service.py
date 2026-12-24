from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from apps.cart.models import Cart, CartItem, CartStatus
from apps.orders.models import Order, OrderStatus
from apps.prices.models import (
    Discount,
    OrderDiscountSchedule,
    OrderDiscountTier,
    Price,
)

from apps.orders.tests.factories import (
    create_currency,
    create_product,
    create_user,
)
from apps.catalog.services.product_name import ProductNameService
from apps.orders.services import create_order_from_cart


class CheckoutServiceTests(TestCase):
    def setUp(self):
        self.user = create_user(
            username="checkout_service_user",
            email="checkout_service@example.com",
        )
        self.currency = create_currency()

        self.product = create_product(
            article="CHECKOUT-SERVICE-001",
        )

        Price.objects.create(
            product=self.product,
            currency=self.currency,
            amount=Decimal("100.00"),
            valid_from=timezone.now(),
        )

        self.cart = Cart.objects.create(
            customer=self.user,
            status=CartStatus.BUSY,
        )

        CartItem.objects.create(
            cart=self.cart,
            product=self.product,
            quantity=2,
        )

    def create_volume_tier(
        self,
        percent,
        minimum=Decimal("0.00"),
        maximum=None,
        **schedule_fields,
    ):
        schedule = OrderDiscountSchedule.objects.create(
            name="Test order discount",
            status=schedule_fields.pop("status", True),
            **schedule_fields,
        )
        return OrderDiscountTier.objects.create(
            schedule=schedule,
            min_order_amount=minimum,
            max_order_amount=maximum,
            discount_percent=percent,
        )

    def test_checkout_creates_order_and_items_and_clears_cart(self):
        at = timezone.now()
        order_data = {
            "customer_name": "Иван Иванов",
            "customer_phone": "+380501234567",
            "delivery_first_name": "Иван",
            "delivery_last_name": "Иванов",
            "delivery_country": "Украина",
            "delivery_city": "Днепр",
            "delivery_address_line": "ул. Тестовая, 1",
        }

        # Сервис Checkout будет добавлен следующим шагом.
        from apps.orders.services import create_order_from_cart

        order = create_order_from_cart(
            cart=self.cart,
            customer=self.user,
            currency=self.currency,
            order_data=order_data,
            at=at,
        )

        self.assertIsInstance(order, Order)
        self.assertEqual(order.customer, self.user)
        self.assertEqual(order.currency, self.currency)
        self.assertIsNone(order.exchange_rate)
        self.assertEqual(order.status, OrderStatus.NEW)

        self.assertEqual(
            order.number,
            f"SmEl-{timezone.localdate(at):%Y%m%d}-{order.ord_code.rsplit('-', 1)[-1]}",
        )

        self.assertEqual(order.subtotal, Decimal("200.00"))
        self.assertEqual(order.product_discount_total, Decimal("0.00"))
        self.assertEqual(order.order_discount, Decimal("0.00"))
        self.assertEqual(order.promotion_discount, Decimal("0.00"))
        self.assertEqual(order.total, Decimal("200.00"))

        item = order.items.get()

        self.assertEqual(item.product, self.product)
        self.assertEqual(item.article, self.product.prd_article)
        self.assertEqual(
            item.product_name,
            ProductNameService.build(self.product),
        )
        self.assertEqual(item.quantity, 2)
        self.assertEqual(item.unit_price, Decimal("100.00"))
        self.assertEqual(item.discount, Decimal("0.00"))
        self.assertEqual(item.total, Decimal("200.00"))

        self.assertFalse(CartItem.objects.filter(cart=self.cart).exists())

    def test_checkout_saves_product_discount_in_order_item(self):
        at = timezone.now()

        order_data = {
            "customer_name": "Иван Иванов",
            "customer_phone": "+380501234567",
            "delivery_first_name": "Иван",
            "delivery_last_name": "Иванов",
            "delivery_country": "Украина",
            "delivery_city": "Днепр",
            "delivery_address_line": "ул. Тестовая, 1",
        }

        from apps.prices.models import Discount
        from apps.orders.services import create_order_from_cart

        Discount.objects.create(
            product=self.product,
            type=Discount.DISCOUNT_TYPE_PERCENT,
            value=Decimal("10.00"),
            valid_from=at,
        )

        order = create_order_from_cart(
            cart=self.cart,
            customer=self.user,
            currency=self.currency,
            order_data=order_data,
            at=at,
        )

        item = order.items.get()

        self.assertEqual(
            item.discount,
            Decimal("10.00"),
        )

    def test_checkout_calculates_product_discount_total(self):
        at = timezone.now()

        order_data = {
            "customer_name": "Иван Иванов",
            "customer_phone": "+380501234567",
            "delivery_first_name": "Иван",
            "delivery_last_name": "Иванов",
            "delivery_country": "Украина",
            "delivery_city": "Днепр",
            "delivery_address_line": "ул. Тестовая, 1",
        }

        from apps.prices.models import Discount
        from apps.orders.services import create_order_from_cart

        Discount.objects.create(
            product=self.product,
            type=Discount.DISCOUNT_TYPE_PERCENT,
            value=Decimal("10.00"),
            valid_from=at,
        )

        order = create_order_from_cart(
            cart=self.cart,
            customer=self.user,
            currency=self.currency,
            order_data=order_data,
            at=at,
        )

        self.assertEqual(
            order.subtotal,
            Decimal("180.00"),
        )

        self.assertEqual(
            order.product_discount_total,
            Decimal("20.00"),
        )

        self.assertEqual(
            order.total,
            Decimal("180.00"),
        )

    def test_checkout_creates_all_order_items_for_multiple_products(self):
        second_product = create_product(
            article="CHECKOUT-SERVICE-002",
        )

        Price.objects.create(
            product=second_product,
            currency=self.currency,
            amount=Decimal("50.00"),
            valid_from=timezone.now(),
        )

        CartItem.objects.create(
            cart=self.cart,
            product=second_product,
            quantity=3,
        )

        at = timezone.now()

        order_data = {
            "customer_name": "Иван Иванов",
            "customer_phone": "+380501234567",
            "delivery_first_name": "Иван",
            "delivery_last_name": "Иванов",
            "delivery_middle_name": "Иванович",
            "delivery_phone": "+380501234567",
            "delivery_country": "Украина",
            "delivery_region": "Днепропетровская область",
            "delivery_city": "Днепр",
            "delivery_postal_code": "49000",
            "delivery_address_line": "ул. Центральная, 1",
            "delivery_apartment": "10",
        }

        from apps.orders.services import create_order_from_cart

        order = create_order_from_cart(
            cart=self.cart,
            customer=self.user,
            currency=self.currency,
            order_data=order_data,
            at=at,
        )

        self.assertEqual(
            order.items.count(),
            2,
        )

        self.assertEqual(
            order.items.get(product=self.product).quantity,
            2,
        )

        self.assertEqual(
            order.items.get(product=second_product).quantity,
            3,
        )

    def test_checkout_calculates_total_for_multiple_products_with_discount(self):
        from apps.prices.models import Discount

        second_product = create_product(
            article="CHECKOUT-SERVICE-003",
        )

        Price.objects.create(
            product=second_product,
            currency=self.currency,
            amount=Decimal("50.00"),
            valid_from=timezone.now(),
        )

        at = timezone.now()

        Discount.objects.create(
            product=second_product,
            type=Discount.DISCOUNT_TYPE_PERCENT,
            value=Decimal("20.00"),
            valid_from=at,
        )

        CartItem.objects.create(
            cart=self.cart,
            product=second_product,
            quantity=3,
        )

        order_data = {
            "customer_name": "Иван Иванов",
            "customer_phone": "+380501234567",
            "delivery_first_name": "Иван",
            "delivery_last_name": "Иванов",
            "delivery_middle_name": "Иванович",
            "delivery_phone": "+380501234567",
            "delivery_country": "Украина",
            "delivery_region": "Днепропетровская область",
            "delivery_city": "Днепр",
            "delivery_postal_code": "49000",
            "delivery_address_line": "ул. Центральная, 1",
            "delivery_apartment": "10",
        }

        from apps.orders.services import create_order_from_cart

        order = create_order_from_cart(
            cart=self.cart,
            customer=self.user,
            currency=self.currency,
            order_data=order_data,
            at=at,
        )

        self.assertEqual(
            order.subtotal,
            Decimal("320.00"),
        )
        self.assertEqual(
            order.product_discount_total,
            Decimal("30.00"),
        )
        self.assertEqual(
            order.total,
            Decimal("320.00"),
        )

    def test_checkout_saves_correct_values_for_multiple_order_items(self):
        from apps.prices.models import Discount

        second_product = create_product(
            article="CHECKOUT-SERVICE-004",
        )

        Price.objects.create(
            product=second_product,
            currency=self.currency,
            amount=50,
            valid_from=timezone.now(),
        )

        at = timezone.now()

        Discount.objects.create(
            product=second_product,
            type=Discount.DISCOUNT_TYPE_PERCENT,
            value=Decimal("20.00"),
            valid_from=at,
        )

        CartItem.objects.create(
            cart=self.cart,
            product=second_product,
            quantity=3,
        )

        order_data = {
            "customer_name": "Иван Иванов",
            "customer_phone": "+380501234567",
            "delivery_first_name": "Иван",
            "delivery_last_name": "Иванов",
            "delivery_middle_name": "Иванович",
            "delivery_phone": "+380501234567",
            "delivery_country": "Украина",
            "delivery_region": "Днепропетровская область",
            "delivery_city": "Днепр",
            "delivery_postal_code": "49000",
            "delivery_address_line": "ул. Центральная, 1",
            "delivery_apartment": "10",
        }

        from apps.orders.services import create_order_from_cart

        order = create_order_from_cart(
            cart=self.cart,
            customer=self.user,
            currency=self.currency,
            order_data=order_data,
            at=at,
        )

        first_item = order.items.get(
            product=self.product,
        )
        second_item = order.items.get(
            product=second_product,
        )

        self.assertEqual(first_item.quantity, 2)
        self.assertEqual(first_item.unit_price, Decimal("100.00"))
        self.assertEqual(first_item.discount, Decimal("0.00"))
        self.assertEqual(first_item.total, Decimal("200.00"))

        self.assertEqual(second_item.quantity, 3)
        self.assertEqual(second_item.unit_price, Decimal("40.00"))
        self.assertEqual(second_item.discount, Decimal("10.00"))
        self.assertEqual(second_item.total, Decimal("120.00"))

    def test_checkout_applies_order_discount_to_total(self):
        self.create_volume_tier(Decimal("10.00"))
        from apps.orders.services import create_order_from_cart

        at = timezone.now()

        order_data = {
            "customer_name": "Иван Иванов",
            "customer_phone": "+380501234567",
            "delivery_first_name": "Иван",
            "delivery_last_name": "Иванов",
            "delivery_middle_name": "Иванович",
            "delivery_phone": "+380501234567",
            "delivery_country": "Украина",
            "delivery_region": "Днепропетровская область",
            "delivery_city": "Днепр",
            "delivery_postal_code": "49000",
            "delivery_address_line": "ул. Центральная, 1",
            "delivery_apartment": "10",
        }

        order = create_order_from_cart(
            cart=self.cart,
            customer=self.user,
            currency=self.currency,
            order_data=order_data,
            at=at,
        )

        self.assertEqual(
            order.subtotal,
            Decimal("200.00"),
        )
        self.assertEqual(
            order.product_discount_total,
            Decimal("0.00"),
        )
        self.assertEqual(
            order.order_discount,
            Decimal("20.00"),
        )
        self.assertEqual(
            order.promotion_discount,
            Decimal("0.00"),
        )
        self.assertEqual(
            order.total,
            Decimal("180.00"),
        )

    def test_checkout_uses_matching_tier_and_upper_bound_is_exclusive(self):
        self.create_volume_tier(
            Decimal("5.00"),
            minimum=Decimal("0.00"),
            maximum=Decimal("200.00"),
        )
        self.create_volume_tier(
            Decimal("12.00"),
            minimum=Decimal("200.00"),
            maximum=Decimal("300.00"),
        )
        self.create_volume_tier(
            Decimal("50.00"),
            minimum=Decimal("0.00"),
            maximum=Decimal("200.00"),
        )

        order = create_order_from_cart(
            cart=self.cart,
            customer=self.user,
            currency=self.currency,
            order_data={
                "customer_name": "Иван Иванов",
                "customer_phone": "+380501234567",
                "delivery_first_name": "Иван",
                "delivery_last_name": "Иванов",
                "delivery_country": "Украина",
                "delivery_city": "Днепр",
                "delivery_address_line": "ул. Центральная, 1",
            },
            at=timezone.now(),
        )

        self.assertEqual(order.order_discount, Decimal("24.00"))
        self.assertEqual(order.total, Decimal("176.00"))

    def test_checkout_ignores_inactive_and_not_yet_active_schedules(self):
        at = timezone.now()
        self.create_volume_tier(Decimal("100.00"), status=False)
        self.create_volume_tier(
            Decimal("50.00"),
            valid_from=timezone.localdate(at) + timedelta(days=1),
        )

        order = create_order_from_cart(
            cart=self.cart,
            customer=self.user,
            currency=self.currency,
            order_data={
                "customer_name": "Иван Иванов",
                "customer_phone": "+380501234567",
                "delivery_first_name": "Иван",
                "delivery_last_name": "Иванов",
                "delivery_country": "Украина",
                "delivery_city": "Днепр",
                "delivery_address_line": "ул. Центральная, 1",
            },
            at=at,
        )

        self.assertEqual(order.order_discount, Decimal("0.00"))
        self.assertEqual(order.total, Decimal("200.00"))

    def test_checkout_ignores_client_promotion_discount(self):
        self.create_volume_tier(Decimal("10.00"))
        from apps.orders.services import create_order_from_cart

        at = timezone.now()

        order_data = {
            "customer_name": "Иван Иванов",
            "customer_phone": "+380501234567",
            "delivery_first_name": "Иван",
            "delivery_last_name": "Иванов",
            "delivery_middle_name": "Иванович",
            "delivery_phone": "+380501234567",
            "delivery_country": "Украина",
            "delivery_region": "Днепропетровская область",
            "delivery_city": "Днепр",
            "delivery_postal_code": "49000",
            "delivery_address_line": "ул. Центральная, 1",
            "delivery_apartment": "10",
            "promotion_discount": Decimal("10.00"),
        }

        order = create_order_from_cart(
            cart=self.cart,
            customer=self.user,
            currency=self.currency,
            order_data=order_data,
            at=at,
        )

        self.assertEqual(
            order.subtotal,
            Decimal("200.00"),
        )
        self.assertEqual(
            order.product_discount_total,
            Decimal("0.00"),
        )
        self.assertEqual(
            order.order_discount,
            Decimal("20.00"),
        )
        self.assertEqual(
            order.promotion_discount,
            Decimal("0.00"),
        )
        self.assertEqual(
            order.total,
            Decimal("180.00"),
        )

    def test_checkout_ignores_client_discount_amounts(self):
        Discount.objects.create(
            product=self.product,
            type=Discount.DISCOUNT_TYPE_PERCENT,
            value=Decimal("10.00"),
            valid_from=timezone.now(),
            is_active=True,
        )

        order = create_order_from_cart(
            cart=self.cart,
            customer=self.user,
            currency=self.currency,
            order_data={
                "customer_name": "Иван Иванов",
                "customer_phone": "+380501234567",
                "delivery_first_name": "Иван",
                "delivery_last_name": "Иванов",
                "delivery_country": "Украина",
                "delivery_city": "Днепр",
                "delivery_address_line": "ул. Центральная, 1",
                "order_discount": Decimal("181.00"),
                "promotion_discount": Decimal("0.00"),
            },
            at=timezone.now(),
        )
        self.assertEqual(order.subtotal, Decimal("180.00"))
        self.assertEqual(order.order_discount, Decimal("0.00"))
        self.assertEqual(order.total, Decimal("180.00"))

    def test_checkout_ignores_client_discount_even_when_product_is_discounted(self):
        from apps.prices.models import Discount
        from apps.orders.services import create_order_from_cart

        at = timezone.now()

        Discount.objects.create(
            product=self.product,
            type=Discount.DISCOUNT_TYPE_PERCENT,
            value=Decimal("10.00"),
            valid_from=at,
        )

        order_data = {
            "customer_name": "Иван Иванов",
            "customer_phone": "+380501234567",
            "delivery_first_name": "Иван",
            "delivery_last_name": "Иванов",
            "delivery_middle_name": "Иванович",
            "delivery_phone": "+380501234567",
            "delivery_country": "Украина",
            "delivery_region": "Днепропетровская область",
            "delivery_city": "Днепр",
            "delivery_postal_code": "49000",
            "delivery_address_line": "ул. Центральная, 1",
            "delivery_apartment": "10",
            "order_discount": Decimal("181.00"),
            "promotion_discount": Decimal("0.00"),
        }

        order = create_order_from_cart(
            cart=self.cart,
            customer=self.user,
            currency=self.currency,
            order_data=order_data,
            at=at,
        )
        self.assertEqual(order.order_discount, Decimal("0.00"))
        self.assertEqual(order.total, Decimal("180.00"))
