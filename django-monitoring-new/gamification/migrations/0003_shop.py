import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('start_app', '0001_initial'),
        ('gamification', '0002_taskcompletion_gems_awarded'),
    ]

    operations = [
        migrations.CreateModel(
            name='Prize',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=120)),
                ('description', models.TextField(blank=True, default='')),
                ('gem_cost', models.PositiveIntegerField(default=1)),
                ('active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('pairing', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='prizes', to='gamification.pairing')),
            ],
        ),
        migrations.CreateModel(
            name='TimePurchase',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('package_name', models.CharField(max_length=255)),
                ('app_name', models.CharField(blank=True, default='', max_length=255)),
                ('minutes', models.PositiveIntegerField(default=60)),
                ('stars_cost', models.PositiveIntegerField(default=0)),
                ('status', models.CharField(choices=[('REQUESTED', 'Requested'), ('APPROVED', 'Approved'), ('DENIED', 'Denied')], default='REQUESTED', max_length=10)),
                ('requested_at', models.DateTimeField(auto_now_add=True)),
                ('approved_at', models.DateTimeField(blank=True, null=True)),
                ('expires_at', models.DateTimeField(blank=True, null=True)),
                ('device', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='time_purchases', to='start_app.device')),
                ('pairing', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='time_purchases', to='gamification.pairing')),
            ],
        ),
        migrations.CreateModel(
            name='PrizeRedemption',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('prize_name', models.CharField(max_length=120)),
                ('gem_cost', models.PositiveIntegerField(default=0)),
                ('paid_currency', models.CharField(choices=[('GEMS', 'Gems'), ('STARS', 'Stars')], default='GEMS', max_length=8)),
                ('stars_spent', models.PositiveIntegerField(default=0)),
                ('gems_spent', models.PositiveIntegerField(default=0)),
                ('status', models.CharField(choices=[('REQUESTED', 'Requested'), ('APPROVED', 'Approved'), ('RECEIVED', 'Received'), ('DENIED', 'Denied')], default='REQUESTED', max_length=10)),
                ('requested_at', models.DateTimeField(auto_now_add=True)),
                ('approved_at', models.DateTimeField(blank=True, null=True)),
                ('received_at', models.DateTimeField(blank=True, null=True)),
                ('pairing', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='redemptions', to='gamification.pairing')),
                ('prize', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='redemptions', to='gamification.prize')),
            ],
        ),
    ]
