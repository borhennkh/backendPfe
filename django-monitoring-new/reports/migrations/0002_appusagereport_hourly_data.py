from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('reports', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='appusagereport',
            name='hourly_data',
            field=models.JSONField(default=list),
        ),
    ]
