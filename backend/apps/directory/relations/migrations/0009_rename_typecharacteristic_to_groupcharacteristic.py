from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("relations", "0008_rename_seriestype_to_seriesgroup"),
        ("common", "0001_initial"),
        ("characteristics", "0001_initial"),
    ]

    operations = [
        migrations.RenameModel(
            old_name="TypeCharacteristic",
            new_name="GroupCharacteristic",
        ),
        migrations.RenameField(
            model_name="groupcharacteristic",
            old_name="tch_type",
            new_name="grp_group",
        ),
        migrations.RenameField(
            model_name="groupcharacteristic",
            old_name="tch_characteristic",
            new_name="grp_characteristic",
        ),
        migrations.RenameField(
            model_name="groupcharacteristic",
            old_name="tch_status",
            new_name="grp_status",
        ),
        migrations.AlterField(
            model_name="groupcharacteristic",
            name="grp_group",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="group_characteristics",
                to="common.group",
                verbose_name="Group",
            ),
        ),
        migrations.AlterField(
            model_name="groupcharacteristic",
            name="grp_characteristic",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="group_characteristics",
                to="characteristics.characteristic",
                verbose_name="Characteristic",
            ),
        ),
        migrations.RemoveConstraint(
            model_name="groupcharacteristic",
            name="unique_type_characteristic",
        ),
        migrations.AddConstraint(
            model_name="groupcharacteristic",
            constraint=models.UniqueConstraint(
                fields=("grp_group", "grp_characteristic"),
                name="unique_group_characteristic",
            ),
        ),
        migrations.AlterModelTable(
            name="groupcharacteristic",
            table="relations_group_characteristic",
        ),
        migrations.AlterModelOptions(
            name="groupcharacteristic",
            options={
                "ordering": ("grp_group", "grp_characteristic"),
                "verbose_name": "Group \u2014 characteristic relationship",
                "verbose_name_plural": "Group \u2014 characteristic relationships",
            },
        ),
    ]
