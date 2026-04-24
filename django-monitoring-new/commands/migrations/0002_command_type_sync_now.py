from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('commands', '0001_initial'),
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
                ],
                max_length=10,
            ),
        ),
    ]
