import uuid

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('start_app', '0004_device_permission_flags'),
        ('commands', '0004_applimit'),
    ]

    operations = [
        migrations.CreateModel(
            name='Routine',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=64)),
                ('rules', models.JSONField(default=list)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('device', models.ForeignKey(on_delete=models.deletion.CASCADE, related_name='routines', to='start_app.device')),
            ],
            options={
                'unique_together': {('device', 'name')},
            },
        ),
    ]
