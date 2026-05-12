import uuid

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('start_app', '0004_device_permission_flags'),
        ('commands', '0003_command_reason'),
    ]

    operations = [
        migrations.CreateModel(
            name='AppLimit',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('package_name', models.CharField(max_length=255)),
                ('app_name', models.CharField(blank=True, default='', max_length=255)),
                ('daily_minutes', models.PositiveIntegerField(blank=True, null=True)),
                ('allowed_start_hour', models.PositiveSmallIntegerField(blank=True, null=True)),
                ('allowed_end_hour', models.PositiveSmallIntegerField(blank=True, null=True)),
                ('active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('device', models.ForeignKey(on_delete=models.deletion.CASCADE, related_name='app_limits', to='start_app.device')),
            ],
            options={
                'unique_together': {('device', 'package_name')},
            },
        ),
    ]
