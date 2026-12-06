from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("relations", "0007_executiongroup_delete_typeexecution_and_more"),
        ("common", "0001_initial"),
    ]

    operations = [
        migrations.RenameModel(
            old_name="SeriesType",
            new_name="SeriesGroup",
        ),
        migrations.RenameField(
            model_name="seriesgroup",
            old_name="type",
            new_name="group",
        ),
        migrations.AlterField(
            model_name="seriesgroup",
            name="group",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="series_groups",
                to="common.group",
                verbose_name="Group",
            ),
        ),
        migrations.AlterField(
            model_name="seriesgroup",
            name="series",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="series_groups",
                to="common.series",
                verbose_name="Series",
            ),
        ),
        migrations.RemoveConstraint(
            model_name="seriesgroup",
            name="unique_series_type",
        ),
        migrations.AddConstraint(
            model_name="seriesgroup",
            constraint=models.UniqueConstraint(
                fields=("series", "group"),
                name="unique_series_group",
            ),
        ),
        migrations.AlterModelTable(
            name="seriesgroup",
            table="relations_series_group",
        ),
        migrations.AlterModelOptions(
            name="seriesgroup",
            options={
                "verbose_name": "Series \u2014 group relationship",
                "verbose_name_plural": "Series \u2014 group relationships",
            },
        ),
    ]
