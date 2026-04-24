from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('commands', '0002_command_type_sync_now'),
    ]

    operations = [
        migrations.AddField(
            model_name='command',
            name='reason',
            field=models.CharField(blank=True, default='', max_length=64),
        ),
    ]
