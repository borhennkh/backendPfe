from django.db import migrations


class Migration(migrations.Migration):
    """Gracefully remove the Influence / Superpowers feature.

    Drops ParentPowerLog first (it FKs InfluenceAccount), then InfluenceAccount.
    """

    dependencies = [
        ('gamification', '0003_shop'),
    ]

    operations = [
        migrations.DeleteModel(name='ParentPowerLog'),
        migrations.DeleteModel(name='InfluenceAccount'),
    ]
