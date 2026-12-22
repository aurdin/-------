from django.db import migrations, models


CODE_FIELDS = (
    ("Cart", "cart_code", "cart"),
    ("CartItem", "cartitem_code", "cartitem"),
)


def populate_business_codes(apps, schema_editor):
    using = schema_editor.connection.alias
    for model_name, field_name, prefix in CODE_FIELDS:
        model = apps.get_model("cart", model_name)
        for item in model.objects.using(using).only("pk").order_by("pk").iterator():
            model.objects.using(using).filter(pk=item.pk).update(
                **{field_name: f"{prefix}-{item.pk:06d}"}
            )

    if schema_editor.connection.vendor != "postgresql":
        return

    quote_name = schema_editor.connection.ops.quote_name
    with schema_editor.connection.cursor() as cursor:
        for model_name, field_name, _ in CODE_FIELDS:
            model = apps.get_model("cart", model_name)
            table_name = model._meta.db_table
            sequence_name = f"{table_name}_{field_name}_seq"
            cursor.execute(
                f"CREATE SEQUENCE IF NOT EXISTS {quote_name(sequence_name)}"
            )
            cursor.execute(
                f"SELECT MAX({quote_name(model._meta.pk.column)}) "
                f"FROM {quote_name(table_name)}"
            )
            max_id = cursor.fetchone()[0]
            cursor.execute(
                "SELECT setval(%s::regclass, %s, %s)",
                [sequence_name, max_id or 1, max_id is not None],
            )


def drop_business_code_sequences(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return

    quote_name = schema_editor.connection.ops.quote_name
    with schema_editor.connection.cursor() as cursor:
        for model_name, field_name, _ in CODE_FIELDS:
            model = apps.get_model("cart", model_name)
            sequence_name = f"{model._meta.db_table}_{field_name}_seq"
            cursor.execute(
                f"DROP SEQUENCE IF EXISTS {quote_name(sequence_name)}"
            )


class Migration(migrations.Migration):
    dependencies = [
        ("cart", "0003_alter_cart_options_alter_cartitem_options_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="cart",
            name="cart_code",
            field=models.CharField(
                blank=True,
                editable=False,
                max_length=20,
                null=True,
                unique=True,
                verbose_name="Business code",
            ),
        ),
        migrations.AddField(
            model_name="cartitem",
            name="cartitem_code",
            field=models.CharField(
                blank=True,
                editable=False,
                max_length=20,
                null=True,
                unique=True,
                verbose_name="Business code",
            ),
        ),
        migrations.RunPython(
            populate_business_codes,
            drop_business_code_sequences,
        ),
        migrations.AlterField(
            model_name="cart",
            name="cart_code",
            field=models.CharField(
                editable=False,
                max_length=20,
                unique=True,
                verbose_name="Business code",
            ),
        ),
        migrations.AlterField(
            model_name="cartitem",
            name="cartitem_code",
            field=models.CharField(
                editable=False,
                max_length=20,
                unique=True,
                verbose_name="Business code",
            ),
        ),
    ]
