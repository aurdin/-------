from django.db import migrations, models


def normalize_product_image_paths(apps, schema_editor):
    ProductImage = apps.get_model("catalog", "ProductImage")
    database = schema_editor.connection.alias

    for image in ProductImage.objects.using(database).exclude(image=""):
        name = str(image.image).replace("\\", "/")
        normalized = name.rsplit("/", 1)[-1]
        if name != normalized:
            image.image = normalized
            image.save(using=database, update_fields=["image"])


class Migration(migrations.Migration):

    dependencies = [  # noqa: RUF012
        ("catalog", "0021_add_product_characteristic_phr_code"),
    ]

    operations = [  # noqa: RUF012
        migrations.AlterField(
            model_name="productimage",
            name="image",
            field=models.ImageField(upload_to="", verbose_name="Product photo"),
        ),
        migrations.RunPython(normalize_product_image_paths, migrations.RunPython.noop),
    ]
