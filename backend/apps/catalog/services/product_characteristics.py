"""Build localized product characteristic summaries."""

from apps.catalog.services.naming import ProductNameService


class ProductCharacteristicsService:
    LANGUAGES = ProductNameService.LANGUAGES

    @classmethod
    def build(cls, product, language):
        if not product.pk:
            return ""

        lines = []
        characteristics = product.characteristics.filter(status=True).select_related(
            "characteristic__chr_unit", "unit", "value_reference"
        ).order_by("id")

        for item in characteristics:
            characteristic = item.characteristic
            if not characteristic.chr_status:
                continue

            description = ProductNameService.translated(
                characteristic, "chr_description", language
            )
            if not description:
                continue

            name = ProductNameService.translated(
                characteristic, "chr_name", language
            )
            value = ProductNameService.characteristic_values_for_item(item, language)
            if not value:
                continue

            base = " ".join(part for part in (name, value) if part)
            lines.append(f"{base} - {description}" if base else description)

        return "\n".join(lines)

    @classmethod
    def populate(cls, product):
        for language in cls.LANGUAGES:
            setattr(
                product,
                f"prd_characteristics_{language}",
                cls.build(product, language),
            )
