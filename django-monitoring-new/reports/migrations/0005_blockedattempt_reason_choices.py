from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('reports', '0004_appusagereport_updated_at'),
    ]

    operations = [
        migrations.AlterField(
            model_name='blockedattempt',
            name='reason',
            field=models.CharField(
                choices=[
                    ('PARENT_BLOCKED', 'Parent Blocked'),
                    ('DAILY_BUDGET_REACHED', 'Daily Budget Reached'),
                    ('OUTSIDE_ALLOWED_HOURS', 'Outside Allowed Hours'),
                ],
                max_length=32,
            ),
        ),
    ]
