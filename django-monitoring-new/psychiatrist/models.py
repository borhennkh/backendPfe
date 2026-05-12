"""
AI-Psychiatrist data model.

  PatternSignal       — raw numerical signals harvested from monitoring data
                        + gamification engagement signals (one row / child / day)
  PsychiatristReport  — generated weekly report (markdown + structured JSON)
  PsychiatristWarning — real-time red-flag alerts the parent app shows
"""

from __future__ import annotations

import uuid

from django.db import models


class WarningSeverity(models.TextChoices):
    INFO = 'INFO', 'Info'
    LOW = 'LOW', 'Low'
    MEDIUM = 'MEDIUM', 'Medium'
    HIGH = 'HIGH', 'High'
    CRITICAL = 'CRITICAL', 'Critical'


class ReportStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    READY = 'READY', 'Ready'
    FAILED = 'FAILED', 'Failed'


class PatternSignal(models.Model):
    """Daily snapshot of a child's behavioural signals."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    child_id = models.CharField(max_length=64, db_index=True)
    pairing_id = models.CharField(max_length=64, db_index=True, blank=True, default='')
    date = models.DateField()
    total_screen_time_ms = models.BigIntegerField(default=0)
    night_usage_ms = models.BigIntegerField(default=0, help_text='Usage between 21:00 and 06:00 device-local time')
    category_totals = models.JSONField(default=dict, help_text='{Games: ms, Education: ms, ...}')
    education_ratio = models.FloatField(default=0.0)
    games_ratio = models.FloatField(default=0.0)
    social_ratio = models.FloatField(default=0.0)
    avg_engagement_score = models.FloatField(default=0.0)
    activity_count = models.PositiveIntegerField(default=0)
    blocked_attempts = models.PositiveIntegerField(default=0)
    kudos_received = models.PositiveIntegerField(default=0)
    co_adventure_completions = models.PositiveIntegerField(default=0)
    notes = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['child_id', 'date'], name='uniq_pattern_child_date'),
        ]
        indexes = [
            models.Index(fields=['child_id', '-date']),
        ]


class PsychiatristReport(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    child_id = models.CharField(max_length=64, db_index=True)
    parent_id = models.CharField(max_length=64, db_index=True)
    week_start = models.DateField()
    week_end = models.DateField()
    status = models.CharField(max_length=10, choices=ReportStatus.choices, default=ReportStatus.PENDING)
    summary = models.TextField(blank=True, default='', help_text='Parent-friendly markdown')
    diagnosis = models.JSONField(default=dict, help_text='Structured findings: themes, scores, recommendations')
    raw_metrics = models.JSONField(default=dict)
    seen_by_parent = models.BooleanField(default=False)
    seen_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['parent_id', '-week_start']),
        ]


class PsychiatristWarning(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    child_id = models.CharField(max_length=64, db_index=True)
    parent_id = models.CharField(max_length=64, db_index=True)
    severity = models.CharField(max_length=10, choices=WarningSeverity.choices, default=WarningSeverity.INFO)
    pattern_key = models.CharField(max_length=64, help_text='e.g. SLEEP_DISRUPTION, GAMING_SPIKE')
    title = models.CharField(max_length=200)
    message = models.TextField()
    evidence = models.JSONField(default=dict, help_text='Numeric snapshots that triggered this warning')
    suggested_action = models.TextField(blank=True, default='')
    acknowledged = models.BooleanField(default=False)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['parent_id', '-created_at']),
            models.Index(fields=['child_id', '-created_at']),
        ]
