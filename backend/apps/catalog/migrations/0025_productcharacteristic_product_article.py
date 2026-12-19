import django.db.models.deletion
from django.db import migrations, models


def copy_product_articles(apps, schema_editor):
    ProductCharacteristic = apps.get_model("catalog", "ProductCharacteristic")
    database = schema_editor.connection.alias

    for item in ProductCharacteristic.objects.using(database).select_related(
        "legacy_product"
    ).iterator(chunk_size=500):
        item.product_article_id = item.legacy_product.prd_article
        item.save(using=database, update_fields=("product_article",))


def restore_product_ids(apps, schema_editor):
    ProductCharacteristic = apps.get_model("catalog", "ProductCharacteristic")
    database = schema_editor.connection.alias

    for item in ProductCharacteristic.objects.using(database).select_related(
        "product_article"
    ).iterator(chunk_size=500):
        item.legacy_product = item.product_article
        item.save(using=database, update_fields=("legacy_product",))


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0024_backfill_product_characteristic_units"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="productcharacteristic",
            name="uq_product_characteristic",
        ),
        migrations.RenameField(
            model_name="productcharacteristic",
            old_name="product",
            new_name="legacy_product",
        ),
        migrations.AlterField(
            model_name="productcharacteristic",
            name="legacy_product",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="legacy_characteristics",
                to="catalog.product",
            ),
        ),
        migrations.AddField(
            model_name="productcharacteristic",
            name="product_article",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="product_characteristic_migration",
                to="catalog.product",
                to_field="prd_article",
            ),
        ),
        migrations.RunPython(copy_product_articles, restore_product_ids),
        migrations.RemoveField(
            model_name="productcharacteristic",
            name="legacy_product",
        ),
        migrations.RenameField(
            model_name="productcharacteristic",
            old_name="product_article",
            new_name="product",
        ),
        migrations.AlterField(
            model_name="productcharacteristic",
            name="product",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="characteristics",
                to="catalog.product",
                to_field="prd_article",
            ),
        ),
        migrations.AddConstraint(
            model_name="productcharacteristic",
            constraint=models.UniqueConstraint(
                fields=("product", "characteristic"),
                name="uq_product_characteristic",
            ),
        ),
    ]