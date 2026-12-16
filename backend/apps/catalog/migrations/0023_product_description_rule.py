from django.db import migrations, models
import django.db.models.deletion


DEFAULT_CLASSIFIERS = (
    "category",
    "group",
    "type",
    "type_model",
    "execution",
    "protection_degree",
    "color",
    "supply_variant",
    "brand",
    "series",
)


def create_default_description_rule(apps, schema_editor):
    ProductDescriptionRule = apps.get_model("catalog", "ProductDescriptionRule")
    Component = apps.get_model("catalog", "ProductDescriptionRuleComponent")
    database = schema_editor.connection.alias

    rule, _created = ProductDescriptionRule.objects.using(database).get_or_create(
        rule_key="default"
    )
    if not Component.objects.using(database).filter(rule_id=rule.pk).exists():
        Component.objects.using(database).bulk_create(
            [
                Component(rule_id=rule.pk, classifier=classifier, position=position)
                for position, classifier in enumerate(DEFAULT_CLASSIFIERS, start=1)
            ]
        )


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0022_normalize_product_image_paths"),
    ]

    operations = [
        migrations.CreateModel(
            name="ProductDescriptionRule",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "rule_key",
                    models.CharField(
                        default="default",
                        editable=False,
                        max_length=32,
                        unique=True,
                        verbose_name="Key",
                    ),
                ),
            ],
            options={
                "db_table": "catalog_product_description_rule",
                "verbose_name": "Product description rule",
                "verbose_name_plural": "Product description rules",
            },
        ),
        migrations.CreateModel(
            name="ProductDescriptionRuleComponent",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "classifier",
                    models.CharField(
                        choices=[
                            ("category", "Category"),
                            ("group", "Group"),
                            ("type", "Type"),
                            ("type_model", "Type model"),
                            ("execution", "Execution"),
                            ("protection_degree", "Protection degree"),
                            ("color", "Color"),
                            ("supply_variant", "Supply variant"),
                            ("brand", "Brand"),
                            ("series", "Series"),
                        ],
                        max_length=32,
                        verbose_name="Description source",
                    ),
                ),
                (
                    "position",
                    models.PositiveSmallIntegerField(verbose_name="Position"),
                ),
                (
                    "rule",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="components",
                        to="catalog.productdescriptionrule",
                        verbose_name="Rule",
                    ),
                ),
            ],
            options={
                "db_table": "catalog_product_description_rule_component",
                "ordering": ("position", "pk"),
                "verbose_name": "Product description rule item",
                "verbose_name_plural": "Product description rule items",
            },
        ),
        migrations.AddConstraint(
            model_name="productdescriptionrulecomponent",
            constraint=models.UniqueConstraint(
                fields=("rule", "classifier"),
                name="uq_description_rule_classifier",
            ),
        ),
        migrations.RunPython(
            create_default_description_rule,
            migrations.RunPython.noop,
        ),
    ]
