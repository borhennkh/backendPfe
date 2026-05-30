"""
Family Wellbeing data model (internally still the `psychiatrist` app).

  PatternSignal      — daily behavioural snapshot per child (monitoring +
                       gamification + the child's own mood)
  MoodCheckin        — the child's own daily self-reported feeling (1..5)
  WellbeingStatus    — current traffic-light state per child (one row, upserted)
  WellbeingReport    — weekly, parent-facing digest (idempotent per ISO week)
  WellbeingNudge     — a gentle, baseline-relative observation for the parent

NOTE on naming: this is a *supportive wellbeing companion*, not a clinical
instrument. No diagnoses are produced anywhere; findings are framed as
observations and conversation starters.
"""

from __future__ import annotations

import uuid

from django.db import models


class WarningSeverity(models.TextChoices):
    INFO = 'INFO', 'Info'
    LOW = 'LOW', 'Low'
    MEDIUM = 'MEDIUM', 'Medium'
    HIGH = 'HIGH', 'High'
    CRITICAL = 'CRITICAL', 'Critical'   # reserved for the safety/escalation tier


class ReportStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    READY = 'READY', 'Ready'
    FAILED = 'FAILED', 'Failed'


class WellbeingTier(models.TextChoices):
    THRIVING = 'THRIVING', 'Thriving'
    STEADY = 'STEADY', 'Steady'
    WATCH = 'WATCH', 'Watch'
    REACH_OUT = 'REACH_OUT', 'Reach out'


class PatternSignal(models.Model):
    """Daily snapshot of a child's behavioural + emotional signals."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    child_id = models.CharField(max_length=64, db_index=True)
    pairing_id = models.CharField(max_length=64, db_index=True, blank=True, default='')
    date = models.DateField()

    # ── Usage / rhythm ──────────────────────────────────────────────────
    total_screen_time_ms = models.BigIntegerField(default=0)
    night_usage_ms = models.BigIntegerField(default=0, help_text='Usage between 21:00 and 06:00 local time')
    category_totals = models.JSONField(default=dict, help_text='{Games: ms, Education: ms, ...}')
    education_ratio = models.FloatField(default=0.0)
    games_ratio = models.FloatField(default=0.0)
    social_ratio = models.FloatField(default=0.0)
    creative_ratio = models.FloatField(default=0.0, help_text='Drawing / story / making things')

    # ── Engagement / activity ───────────────────────────────────────────
    avg_engagement_score = models.FloatField(default=0.0)
    activity_count = models.PositiveIntegerField(default=0)
    fitness_count = models.PositiveIntegerField(default=0, help_text='Physical-activity completions')

    # ── Connection (parent <-> child warmth) ────────────────────────────
    kudos_received = models.PositiveIntegerField(default=0)
    co_adventure_completions = models.PositiveIntegerField(default=0)
    connection_score = models.FloatField(default=0.0, help_text='0..100, derived from bonding activity')

    # ── Distress / frustration ──────────────────────────────────────────
    blocked_attempts = models.PositiveIntegerField(default=0)
    frustration_score = models.FloatField(default=0.0, help_text='0..100, blocked + denied requests')

    # ── The child's own voice ───────────────────────────────────────────
    mood_avg = models.FloatField(null=True, blank=True, help_text="Child's self-reported mood 1..5 for the day")

    notes = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['child_id', 'date'], name='uniq_pattern_child_date'),
        ]
        indexes = [
            models.Index(fields=['child_id', '-date']),
        ]


class MoodCheckin(models.Model):
    """The child's own daily feeling. 1=very sad … 5=very happy. One per day."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    child_id = models.CharField(max_length=64, db_index=True)
    pairing_id = models.CharField(max_length=64, blank=True, default='')
    date = models.DateField()
    mood = models.PositiveSmallIntegerField(default=3, help_text='1..5')
    note = models.TextField(blank=True, default='')
    media_url = models.URLField(max_length=512, blank=True, default='', help_text='Optional doodle / voice note')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['child_id', 'date'], name='uniq_mood_child_date'),
        ]
        indexes = [
            models.Index(fields=['child_id', '-date']),
        ]


class WellbeingStatus(models.Model):
    """Current traffic-light state for a child. Exactly one row per child."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    child_id = models.CharField(max_length=64, unique=True)
    parent_id = models.CharField(max_length=64, db_index=True)
    tier = models.CharField(max_length=12, choices=WellbeingTier.choices, default=WellbeingTier.STEADY)
    score = models.PositiveSmallIntegerField(default=70, help_text='0..100')
    headline = models.CharField(max_length=200, blank=True, default='')
    domains = models.JSONField(default=dict, help_text='Per-domain 0..100 scores + trend')
    top_factors = models.JSONField(default=list, help_text='What is driving the current status')
    updated_at = models.DateTimeField(auto_now=True)


class PsychiatristReport(models.Model):
    """Weekly parent-facing wellbeing digest. Idempotent per (child, week)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    child_id = models.CharField(max_length=64, db_index=True)
    parent_id = models.CharField(max_length=64, db_index=True)
    week_start = models.DateField()
    week_end = models.DateField()
    status = models.CharField(max_length=10, choices=ReportStatus.choices, default=ReportStatus.PENDING)
    summary = models.TextField(blank=True, default='', help_text='Parent-friendly markdown')
    # Structured findings (formerly "diagnosis"). Observations, never a diagnosis.
    diagnosis = models.JSONField(default=dict, help_text='Structured findings: themes, score, actions, conversation starters')
    raw_metrics = models.JSONField(default=dict)
    seen_by_parent = models.BooleanField(default=False)
    seen_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['child_id', 'week_start'], name='uniq_report_child_week'),
        ]
        indexes = [
            models.Index(fields=['parent_id', '-week_start']),
        ]


class PsychiatristWarning(models.Model):
    """A gentle, baseline-relative observation surfaced to the parent."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    child_id = models.CharField(max_length=64, db_index=True)
    parent_id = models.CharField(max_length=64, db_index=True)
    severity = models.CharField(max_length=10, choices=WarningSeverity.choices, default=WarningSeverity.INFO)
    pattern_key = models.CharField(max_length=64, help_text='e.g. SLEEP_DISRUPTION, MOOD_DECLINE')
    title = models.CharField(max_length=200)
    message = models.TextField()
    evidence = models.JSONField(default=dict, help_text='Numeric snapshots that triggered this')
    suggested_action = models.TextField(blank=True, default='')
    conversation_starter = models.TextField(blank=True, default='', help_text='Age-appropriate way to bring it up')
    is_safety = models.BooleanField(default=False, help_text='Escalation tier — surface professional help')
    acknowledged = models.BooleanField(default=False)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['parent_id', '-created_at']),
            models.Index(fields=['child_id', '-created_at']),
        ]
