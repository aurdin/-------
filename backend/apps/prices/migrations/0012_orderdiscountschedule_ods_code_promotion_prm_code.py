from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("prices", "0011_alter_orderdiscountschedule_options"),
    ]

    operations = [
        migrations.AddField(
            model_name="orderdiscountschedule",
            name="ods_code",
            field=models.CharField(default="", editable=False, max_length=20, unique=True, verbose_name="Code"),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="promotion",
            name="prm_code",
            field=models.CharField(default="", editable=False, max_length=20, unique=True, verbose_name="Code"),
            preserve_default=False,
        ),
    ]
