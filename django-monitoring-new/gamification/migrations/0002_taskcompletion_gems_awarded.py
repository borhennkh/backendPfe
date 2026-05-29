from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('gamification', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='taskcompletion',
            name='gems_awarded',
            field=models.PositiveSmallIntegerField(default=0),
        ),
    ]
