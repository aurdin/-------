from django.db import migrations, models


CODE_FIELDS = (
    ("Prices", "prs_code", "prs"),
    ("PromotionTarget", "pmt_code", "pmt"),
    ("OrderDiscountTier", "odt_code", "odt"),
    ("Currency", "cur_code", "cur"),
    ("Price", "prc_code", "prc"),
    ("ExchangeRate", "exr_code", "exr"),
    ("Discount", "dsc_code", "dsc"),
)


def populate_business_codes(apps, schema_editor):
    using = schema_editor.connection.alias
    for model_name, field_name, prefix in CODE_FIELDS:
        model = apps.get_model("prices", model_name)
        for item in model.objects.using(using).only("pk").order_by("pk").iterator():
            model.objects.using(using).filter(pk=item.pk).update(
                **{field_name: f"{prefix}-{item.pk:06d}"}
            )

    if schema_editor.connection.vendor != "postgresql":
        return

    quote_name = schema_editor.connection.ops.quote_name
    with schema_editor.connection.cursor() as cursor:
        for model_name, field_name, _ in CODE_FIELDS:
            model = apps.get_model("prices", model_name)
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
            model = apps.get_model("prices", model_name)
            sequence_name = f"{model._meta.db_table}_{field_name}_seq"
            cursor.execute(
                f"DROP SEQUENCE IF EXISTS {quote_name(sequence_name)}"
            )


class Migration(migrations.Migration):
    dependencies = [
        ("prices", "0017_currency_name_en_currency_name_ru_currency_name_uk"),
    ]

    operations = [
        migrations.AddField(
            model_name="prices",
            name="prs_code",
            field=models.CharField(
                blank=True,
                editable=False,
                max_length=20,
                null=True,
                unique=True,
                verbose_name="Code",
            ),
        ),
        migrations.AddField(
            model_name="promotiontarget",
            name="pmt_code",
            field=models.CharField(
                blank=True,
                editable=False,
                max_length=20,
                null=True,
                unique=True,
                verbose_name="Code",
            ),
        ),
        migrations.AddField(
            model_name="orderdiscounttier",
            name="odt_code",
            field=models.CharField(
                blank=True,
                editable=False,
                max_length=20,
                null=True,
                unique=True,
                verbose_name="Code",
            ),
        ),
        migrations.AddField(
            model_name="currency",
            name="cur_code",
            field=models.CharField(
                blank=True,
                editable=False,
                max_length=20,
                null=True,
                unique=True,
                verbose_name="Code",
            ),
        ),
        migrations.AddField(
            model_name="price",
            name="prc_code",
            field=models.CharField(
                blank=True,
                editable=False,
                max_length=20,
                null=True,
                unique=True,
                verbose_name="Code",
            ),
        ),
        migrations.AddField(
            model_name="exchangerate",
            name="exr_code",
            field=models.CharField(
                blank=True,
                editable=False,
                max_length=20,
                null=True,
                unique=True,
                verbose_name="Code",
            ),
        ),
        migrations.AddField(
            model_name="discount",
            name="dsc_code",
            field=models.CharField(
                blank=True,
                editable=False,
                max_length=20,
                null=True,
                unique=True,
                verbose_name="Code",
            ),
        ),
        migrations.RunPython(
            populate_business_codes,
            drop_business_code_sequences,
        ),
        migrations.AlterField(
            model_name="prices",
            name="prs_code",
            field=models.CharField(
                editable=False,
                max_length=20,
                unique=True,
                verbose_name="Code",
            ),
        ),
        migrations.AlterField(
            model_name="promotiontarget",
            name="pmt_code",
            field=models.CharField(
                editable=False,
                max_length=20,
                unique=True,
                verbose_name="Code",
            ),
        ),
        migrations.AlterField(
            model_name="orderdiscounttier",
            name="odt_code",
            field=models.CharField(
                editable=False,
                max_length=20,
                unique=True,
                verbose_name="Code",
            ),
        ),
        migrations.AlterField(
            model_name="currency",
            name="cur_code",
            field=models.CharField(
                editable=False,
                max_length=20,
                unique=True,
                verbose_name="Code",
            ),
        ),
        migrations.AlterField(
            model_name="price",
            name="prc_code",
            field=models.CharField(
                editable=False,
                max_length=20,
                unique=True,
                verbose_name="Code",
            ),
        ),
        migrations.AlterField(
            model_name="exchangerate",
            name="exr_code",
            field=models.CharField(
                editable=False,
                max_length=20,
                unique=True,
                verbose_name="Code",
            ),
        ),
        migrations.AlterField(
            model_name="discount",
            name="dsc_code",
            field=models.CharField(
                editable=False,
                max_length=20,
                unique=True,
                verbose_name="Code",
            ),
        ),
    ]
