from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('start_app', '0003_device_installed_apps'),
    ]

    operations = [
        migrations.AddField(
            model_name='device',
            name='usage_access_granted',
            field=models.BooleanField(default=None, null=True),
        ),
        migrations.AddField(
            model_name='device',
            name='accessibility_enabled',
            field=models.BooleanField(default=None, null=True),
        ),
        migrations.AddField(
            model_name='device',
            name='battery_ignored',
            field=models.BooleanField(default=None, null=True),
        ),
    ]
