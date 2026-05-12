from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('reports', '0002_appusagereport_hourly_data'),
    ]

    operations = [
        migrations.AddField(
            model_name='appusagereport',
            name='category_totals',
            field=models.JSONField(default=dict),
        ),
        migrations.CreateModel(
            name='AppCategory',
            fields=[
                ('package_name', models.CharField(max_length=255, primary_key=True, serialize=False)),
                ('category', models.CharField(
                    choices=[
                        ('Games', 'Games'),
                        ('Social', 'Social'),
                        ('Communication', 'Communication'),
                        ('Education', 'Education'),
                        ('Entertainment', 'Entertainment'),
                        ('Other', 'Other'),
                    ],
                    max_length=32,
                )),
                ('source', models.CharField(
                    choices=[('manual', 'Manual'), ('seed', 'Seed')],
                    default='seed',
                    max_length=16,
                )),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={'verbose_name_plural': 'App categories'},
        ),
    ]
