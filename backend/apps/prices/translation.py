from modeltranslation.translator import TranslationOptions, register  # type: ignore

from apps.prices.models import Currency, OrderDiscountSchedule


@register(OrderDiscountSchedule)
class OrderDiscountScheduleTranslationOptions(TranslationOptions):
    fields = ("name", "note")


@register(Currency)
class CurrencyTranslationOptions(TranslationOptions):
    fields = ("name",)
