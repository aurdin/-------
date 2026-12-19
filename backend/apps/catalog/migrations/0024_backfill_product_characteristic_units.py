from django.db import migrations


def backfill_units(apps, schema_editor):
    ProductCharacteristic = apps.get_model("catalog", "ProductCharacteristic")

    for item in ProductCharacteristic.objects.filter(unit__isnull=True).select_related("characteristic"):
        if item.characteristic.chr_unit_id:
            item.unit_id = item.characteristic.chr_unit_id
            item.save(update_fields=("unit",))


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0023_product_description_rule"),
    ]

    operations = [
        migrations.RunPython(backfill_units, migrations.RunPython.noop),
    ]
