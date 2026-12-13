from django.db import migrations


CODE_MODELS = (
    ("catalog", "Product", "prd_code"),
    ("catalog", "ProductNameRule", "pnr_code"),
    ("common", "Category", "cat_code"),
    ("common", "Group", "grp_code"),
    ("common", "Brand", "brd_code"),
    ("common", "Series", "ser_code"),
    ("common", "Type", "typ_code"),
    ("common", "ProtectionDegree", "ptd_code"),
    ("common", "Color", "clr_code"),
    ("common", "TypeModel", "mdl_code"),
    ("common", "Execution", "exc_code"),
    ("common", "SupplyVariant", "sup_code"),
    ("characteristics", "CharacteristicGroup", "chg_code"),
    ("characteristics", "Unit", "unt_code"),
    ("characteristics", "Characteristic", "chr_code"),
    ("characteristics", "CharacteristicValue", "cv_code"),
    ("prices", "Promotion", "prm_code"),
    ("prices", "OrderDiscountSchedule", "ods_code"),
)


def create_code_sequences(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return

    quote_name = schema_editor.connection.ops.quote_name
    with schema_editor.connection.cursor() as cursor:
        for app_label, model_name, field_name in CODE_MODELS:
            model = apps.get_model(app_label, model_name)
            table_name = model._meta.db_table
            sequence_name = f"{table_name}_{field_name}_seq"
            quoted_sequence = quote_name(sequence_name)
            quoted_table = quote_name(table_name)
            quoted_field = quote_name(field_name)

            cursor.execute(f"CREATE SEQUENCE {quoted_sequence}")
            cursor.execute(
                f"""
                SELECT
                    MAX(substring({quoted_field} FROM '([0-9]+)$')::bigint),
                    MAX({quote_name(model._meta.pk.column)})
                FROM {quoted_table}
                """
            )
            max_code_number, max_id = cursor.fetchone()
            cursor.execute(
                "SELECT pg_get_serial_sequence(%s, %s)",
                [table_name, model._meta.pk.column],
            )
            id_sequence = cursor.fetchone()[0]
            if id_sequence is not None:
                cursor.execute(
                    "SELECT pg_sequence_last_value(%s::regclass)",
                    [id_sequence],
                )
                max_id_sequence_value = cursor.fetchone()[0]
            else:
                max_id_sequence_value = None

            existing_values = (
                max_code_number,
                max_id,
                max_id_sequence_value,
            )
            max_number = max(
                (value for value in existing_values if value is not None),
                default=None,
            )
            cursor.execute(
                "SELECT setval(%s::regclass, %s, %s)",
                [sequence_name, max_number or 1, max_number is not None],
            )


def drop_code_sequences(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return

    quote_name = schema_editor.connection.ops.quote_name
    with schema_editor.connection.cursor() as cursor:
        for app_label, model_name, field_name in CODE_MODELS:
            model = apps.get_model(app_label, model_name)
            sequence_name = f"{model._meta.db_table}_{field_name}_seq"
            cursor.execute(f"DROP SEQUENCE IF EXISTS {quote_name(sequence_name)}")


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0014_add_productnamerule_pnr_code"),
        ("characteristics", "0017_alter_characteristic_chr_group"),
        ("common", "0030_protectiondegree_ptd_name_en_and_more"),
        ("prices", "0014_translatable_name_note"),
    ]

    operations = [
        migrations.RunPython(create_code_sequences, drop_code_sequences),
    ]
