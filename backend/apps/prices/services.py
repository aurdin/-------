from decimal import Decimal

from django.db.models import Q
from django.utils import timezone

from apps.prices.models import (
    Currency,
    Discount,
    ExchangeRate,
    OrderDiscountTier,
    Price,
    Prices,
)


def normalize_article(article):
    return (article or "").strip().upper()


def select_base_price(article, on_date=None):
    article_key = normalize_article(article)
    if not article_key:
        return None

    on_date = on_date or timezone.localdate()
    return (
        Prices.objects.filter(
            article_key=article_key,
            status=True,
            valid_from__lte=on_date,
        )
        .filter(Q(valid_to__isnull=True) | Q(valid_to__gte=on_date))
        .order_by("-valid_from", "-created_at", "-pk")
        .first()
    )


def get_base_price_amount(article, on_date=None):
    price = select_base_price(article, on_date)
    return price.amount if price is not None else Decimal("0.00")


def get_current_price(product, currency, at=None):
    at = at or timezone.now()
    return (
        Price.objects.filter(
            product=product,
            currency=currency,
            is_active=True,
            valid_from__lte=at,
        )
        .filter(Q(valid_to__isnull=True) | Q(valid_to__gte=at))
        .order_by("-valid_from", "-pk")
        .first()
    )


def get_current_exchange_rate(base_currency, quote_currency, at=None):
    at = at or timezone.now()
    if base_currency.pk == quote_currency.pk:
        return None
    return (
        ExchangeRate.objects.filter(
            base_currency=base_currency,
            quote_currency=quote_currency,
            valid_from__lte=at,
        )
        .filter(Q(valid_to__isnull=True) | Q(valid_to__gte=at))
        .order_by("-valid_from", "-pk")
        .first()
    )


def get_current_discount(product, at=None):
    at = at or timezone.now()
    return (
        Discount.objects.filter(
            product=product,
            is_active=True,
            valid_from__lte=at,
        )
        .filter(Q(valid_to__isnull=True) | Q(valid_to__gte=at))
        .order_by("-valid_from", "-pk")
        .first()
    )


def calculate_final_price(price, discount=None):
    amount = price.amount
    if discount is None:
        return amount.quantize(Decimal("0.01"))
    if discount.type == Discount.DISCOUNT_TYPE_FIXED:
        final = amount - discount.value
    else:
        final = amount - (amount * discount.value / Decimal("100"))
    if final < 0:
        final = Decimal("0.00")
    return final.quantize(Decimal("0.01"))


def convert_amount(amount, rate):
    if rate is None:
        return amount
    if hasattr(rate, "rate"):
        rate = rate.rate
    return (amount / rate).quantize(Decimal("0.01"))


def calculate_order_volume_discount(*, subtotal, currency, exchange_rate, at=None):
    """Calculate the best active order tier discount in the order currency.

    Tier thresholds are stored in UAH, while order amounts are stored in the
    selected currency. ExchangeRate.rate is UAH per one quote currency unit.
    """
    subtotal = Decimal(subtotal)
    if subtotal <= 0:
        return Decimal("0.00")

    subtotal_uah = subtotal
    if currency.code != "UAH":
        if exchange_rate is None:
            return Decimal("0.00")
        subtotal_uah *= exchange_rate.rate

    on_date = timezone.localdate(at)
    tier = (
        OrderDiscountTier.objects.filter(
            schedule__status=True,
            min_order_amount__lte=subtotal_uah,
        )
        .filter(
            Q(max_order_amount__isnull=True)
            | Q(max_order_amount__gt=subtotal_uah)
        )
        .filter(
            Q(schedule__valid_from__isnull=True)
            | Q(schedule__valid_from__lte=on_date)
        )
        .filter(
            Q(schedule__valid_to__isnull=True)
            | Q(schedule__valid_to__gte=on_date)
        )
        .order_by("-discount_percent", "min_order_amount", "pk")
        .first()
    )
    if tier is None:
        return Decimal("0.00")

    return (subtotal * tier.discount_percent / Decimal("100")).quantize(
        Decimal("0.01")
    )


def get_calculated_price_in_currency(product, currency, at=None):
    at = at or timezone.now()

    price = get_current_price(product, currency, at)
    if price is None:
        try:
            base_currency = Currency.objects.get(code="UAH", is_active=True)
        except Currency.DoesNotExist:
            base_currency = None
        if base_currency is not None:
            price = get_current_price(product, base_currency, at)

    if price is None:
        return None

    exchange_rate = None
    if currency.code != price.currency.code:
        exchange_rate = get_current_exchange_rate(price.currency, currency, at)
        if exchange_rate is None:
            return None

    discount = get_current_discount(product, at)
    final_price = calculate_final_price(price, discount)

    if exchange_rate is not None:
        final_price = convert_amount(final_price, exchange_rate)

    return {
        "price": price,
        "discount": discount,
        "exchange_rate": exchange_rate,
        "final_price": final_price.quantize(Decimal("0.01")),
    }
