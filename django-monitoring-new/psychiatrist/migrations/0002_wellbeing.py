import uuid

import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('psychiatrist', '0001_initial'),
    ]

    operations = [
        # ── PatternSignal: new domain signals ──────────────────────────────
        migrations.AddField(
            model_name='patternsignal',
            name='creative_ratio',
            field=models.FloatField(default=0.0),
        ),
        migrations.AddField(
            model_name='patternsignal',
            name='fitness_count',
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='patternsignal',
            name='connection_score',
            field=models.FloatField(default=0.0),
        ),
        migrations.AddField(
            model_name='patternsignal',
            name='frustration_score',
            field=models.FloatField(default=0.0),
        ),
        migrations.AddField(
            model_name='patternsignal',
            name='mood_avg',
            field=models.FloatField(blank=True, null=True),
        ),
        # ── PsychiatristReport: idempotency + updated_at ────────────────────
        migrations.AddField(
            model_name='psychiatristreport',
            name='updated_at',
            field=models.DateTimeField(auto_now=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AddConstraint(
            model_name='psychiatristreport',
            constraint=models.UniqueConstraint(fields=('child_id', 'week_start'), name='uniq_report_child_week'),
        ),
        # ── PsychiatristWarning: conversation starter + safety tier ─────────
        migrations.AddField(
            model_name='psychiatristwarning',
            name='conversation_starter',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='psychiatristwarning',
            name='is_safety',
            field=models.BooleanField(default=False),
        ),
        # ── MoodCheckin ─────────────────────────────────────────────────────
        migrations.CreateModel(
            name='MoodCheckin',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('child_id', models.CharField(db_index=True, max_length=64)),
                ('pairing_id', models.CharField(blank=True, default='', max_length=64)),
                ('date', models.DateField()),
                ('mood', models.PositiveSmallIntegerField(default=3)),
                ('note', models.TextField(blank=True, default='')),
                ('media_url', models.URLField(blank=True, default='', max_length=512)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
        ),
        migrations.AddConstraint(
            model_name='moodcheckin',
            constraint=models.UniqueConstraint(fields=('child_id', 'date'), name='uniq_mood_child_date'),
        ),
        migrations.AddIndex(
            model_name='moodcheckin',
            index=models.Index(fields=['child_id', '-date'], name='psy_mood_child_date_idx'),
        ),
        # ── WellbeingStatus ─────────────────────────────────────────────────
        migrations.CreateModel(
            name='WellbeingStatus',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('child_id', models.CharField(max_length=64, unique=True)),
                ('parent_id', models.CharField(db_index=True, max_length=64)),
                ('tier', models.CharField(choices=[('THRIVING', 'Thriving'), ('STEADY', 'Steady'), ('WATCH', 'Watch'), ('REACH_OUT', 'Reach out')], default='STEADY', max_length=12)),
                ('score', models.PositiveSmallIntegerField(default=70)),
                ('headline', models.CharField(blank=True, default='', max_length=200)),
                ('domains', models.JSONField(default=dict)),
                ('top_factors', models.JSONField(default=list)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
        ),
    ]
