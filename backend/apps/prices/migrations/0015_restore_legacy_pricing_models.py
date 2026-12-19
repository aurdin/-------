import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("prices", "0014_translatable_name_note"),
        ("catalog", "0025_productcharacteristic_product_article"),
    ]

    operations = [
        migrations.CreateModel(
            name="Currency",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(max_length=10, unique=True)),
                ("name", models.CharField(max_length=100)),
                ("symbol", models.CharField(blank=True, max_length=10)),
                ("is_active", models.BooleanField(default=True)),
            ],
            options={"db_table": "prices_currency", "ordering": ("code",)},
        ),
        migrations.CreateModel(
            name="Price",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("amount", models.DecimalField(decimal_places=2, max_digits=12)),
                ("valid_from", models.DateTimeField()),
                ("valid_to", models.DateTimeField(blank=True, null=True)),
                ("is_active", models.BooleanField(default=True)),
                ("currency", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="legacy_prices", to="prices.currency")),
                ("product", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="legacy_prices", to="catalog.product")),
            ],
            options={"db_table": "prices_price", "ordering": ("-valid_from", "-pk")},
        ),
        migrations.CreateModel(
            name="ExchangeRate",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("rate", models.DecimalField(decimal_places=8, max_digits=18)),
                ("valid_from", models.DateTimeField()),
                ("valid_to", models.DateTimeField(blank=True, null=True)),
                ("base_currency", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="exchange_rates_as_base", to="prices.currency")),
                ("quote_currency", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="exchange_rates_as_quote", to="prices.currency")),
            ],
            options={"db_table": "prices_exchange_rate", "ordering": ("-valid_from", "-pk")},
        ),
        migrations.CreateModel(
            name="Discount",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("type", models.CharField(choices=[("percent", "Percent"), ("fixed", "Fixed")], max_length=10)),
                ("value", models.DecimalField(decimal_places=2, max_digits=12)),
                ("valid_from", models.DateTimeField()),
                ("valid_to", models.DateTimeField(blank=True, null=True)),
                ("is_active", models.BooleanField(default=True)),
                ("product", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="legacy_discounts", to="catalog.product")),
            ],
            options={"db_table": "prices_discount", "ordering": ("-valid_from", "-pk")},
        ),
        migrations.AddConstraint(model_name="price", constraint=models.CheckConstraint(condition=models.Q(("amount__gte", 0)), name="ck_legacy_price_amount_nonnegative")),
        migrations.AddConstraint(model_name="price", constraint=models.CheckConstraint(condition=models.Q(("valid_to__isnull", True), ("valid_to__gte", models.F("valid_from")), _connector="OR"), name="ck_legacy_price_valid_period")),
        migrations.AddConstraint(model_name="exchangerate", constraint=models.CheckConstraint(condition=models.Q(("rate__gt", 0)), name="ck_exchange_rate_positive")),
        migrations.AddConstraint(model_name="exchangerate", constraint=models.CheckConstraint(condition=models.Q(("valid_to__isnull", True), ("valid_to__gte", models.F("valid_from")), _connector="OR"), name="ck_exchange_rate_valid_period")),
        migrations.AddConstraint(model_name="discount", constraint=models.CheckConstraint(condition=models.Q(("value__gte", 0)), name="ck_legacy_discount_value_nonnegative")),
        migrations.AddConstraint(model_name="discount", constraint=models.CheckConstraint(condition=models.Q(("valid_to__isnull", True), ("valid_to__gte", models.F("valid_from")), _connector="OR"), name="ck_legacy_discount_valid_period")),
    ]
