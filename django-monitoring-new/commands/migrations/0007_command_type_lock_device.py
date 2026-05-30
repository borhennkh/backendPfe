from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('commands', '0006_deviceschedule'),
    ]

    operations = [
        migrations.AlterField(
            model_name='command',
            name='type',
            field=models.CharField(
                choices=[
                    ('BLOCK', 'Block App'),
                    ('UNBLOCK', 'Unblock App'),
                    ('SYNC_NOW', 'Sync Now'),
                    ('LOCK_DEVICE', 'Lock Device'),
                ],
                max_length=15,
            ),
        ),
    ]
