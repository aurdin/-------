"""Build localized product descriptions from linked classification records."""

import textwrap

from django.core.exceptions import ImproperlyConfigured

from apps.catalog.models import ProductDescriptionRuleComponent


class ProductDescriptionService:
    LANGUAGES = ("en", "ru", "uk")
    INDENT = "    "

    DESCRIPTION_FIELDS = {
        "category": "cat_description",
        "group": "grp_description",
        "type": "typ_description",
        "type_model": "mdl_description",
        "execution": "exc_description",
        "protection_degree": "ptd_description",
        "color": "clr_description",
        "supply_variant": "sup_description",
        "brand": "brd_description",
        "series": "ser_description",
    }

    @classmethod
    def get_classifiers(cls):
        classifiers = tuple(
            ProductDescriptionRuleComponent.objects.filter(
                rule__rule_key="default"
            )
            .order_by("position", "pk")
            .values_list("classifier", flat=True)
        )
        if (
            len(classifiers) != len(cls.DESCRIPTION_FIELDS)
            or set(classifiers) != set(cls.DESCRIPTION_FIELDS)
        ):
            raise ImproperlyConfigured(
                "The product description rule must contain every classifier once."
            )
        return tuple(
            (classifier, cls.DESCRIPTION_FIELDS[classifier])
            for classifier in classifiers
        )

    @classmethod
    def build(cls, product, language, classifiers=None):
        if classifiers is None:
            classifiers = cls.get_classifiers()
        descriptions = []
        seen = set()
        for relation_name, description_field in classifiers:
            if not getattr(product, f"{relation_name}_id", None):
                continue

            classifier = getattr(product, relation_name)
            description = (
                getattr(classifier, f"{description_field}_{language}", None)
                or getattr(classifier, description_field, "")
                or ""
            )
            description = str(description).strip()
            if description and description not in seen:
                seen.add(description)
                descriptions.append(textwrap.indent(description, cls.INDENT))

        return "\n".join(descriptions)

    @classmethod
    def populate(cls, product, classifiers=None):
        if classifiers is None:
            classifiers = cls.get_classifiers()
        for language in cls.LANGUAGES:
            setattr(
                product,
                f"prd_description_{language}",
                cls.build(product, language, classifiers),
            )
