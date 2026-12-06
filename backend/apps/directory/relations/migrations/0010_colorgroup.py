from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("relations", "0009_rename_typecharacteristic_to_groupcharacteristic"),
        ("common", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="ColorGroup",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("status", models.BooleanField(default=True, verbose_name="Status")),
                ("color", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="color_groups",
                    to="common.color",
                    verbose_name="Color",
                )),
                ("group", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="color_groups",
                    to="common.group",
                    verbose_name="Group",
                )),
            ],
            options={
                "verbose_name": "Color \u2014 group relationship",
                "verbose_name_plural": "Color \u2014 group relationships",
                "db_table": "relations_color_group",
                "db_table_comment": "\u0421\u0432\u044f\u0437\u044c \u0446\u0432\u0435\u0442\u043e\u0432 \u0438 \u0433\u0440\u0443\u043f\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0446\u0438\u0438",
            },
        ),
        migrations.AddConstraint(
            model_name="colorgroup",
            constraint=models.UniqueConstraint(
                fields=("color", "group"),
                name="unique_color_group",
            ),
        ),
    ]
