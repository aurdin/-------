from modeltranslation.translator import TranslationOptions, register  # type: ignore

from apps.prices.models import OrderDiscountSchedule


@register(OrderDiscountSchedule)
class OrderDiscountScheduleTranslationOptions(TranslationOptions):
    fields = ("name", "note")
