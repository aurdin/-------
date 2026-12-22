from django.db import migrations, models


def populate_order_codes(apps, schema_editor):
    Order = apps.get_model("orders", "Order")
    using = schema_editor.connection.alias

    for order in Order.objects.using(using).only("pk").order_by("pk").iterator():
        Order.objects.using(using).filter(pk=order.pk).update(
            ord_code=f"ord-{order.pk:06d}"
        )

    if schema_editor.connection.vendor != "postgresql":
        return

    quote_name = schema_editor.connection.ops.quote_name
    table_name = Order._meta.db_table
    sequence_name = f"{table_name}_ord_code_seq"
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(
            f"CREATE SEQUENCE IF NOT EXISTS {quote_name(sequence_name)}"
        )
        cursor.execute(
            f"SELECT MAX({quote_name(Order._meta.pk.column)}) "
            f"FROM {quote_name(table_name)}"
        )
        max_id = cursor.fetchone()[0]
        cursor.execute(
            "SELECT setval(%s::regclass, %s, %s)",
            [sequence_name, max_id or 1, max_id is not None],
        )


def drop_order_code_sequence(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return

    Order = apps.get_model("orders", "Order")
    sequence_name = f"{Order._meta.db_table}_ord_code_seq"
    quote_name = schema_editor.connection.ops.quote_name
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(
            f"DROP SEQUENCE IF EXISTS {quote_name(sequence_name)}"
        )


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0011_alter_ordernumbersequence_value"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="ord_code",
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
            populate_order_codes,
            drop_order_code_sequence,
        ),
        migrations.AlterField(
            model_name="order",
            name="ord_code",
            field=models.CharField(
                editable=False,
                max_length=20,
                unique=True,
                verbose_name="Business code",
            ),
        ),
    ]
