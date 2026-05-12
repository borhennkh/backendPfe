import uuid

from django.db import models

from start_app.models import Device


CATEGORY_CHOICES = [
    ('Games', 'Games'),
    ('Social', 'Social'),
    ('Communication', 'Communication'),
    ('Education', 'Education'),
    ('Entertainment', 'Entertainment'),
    ('Other', 'Other'),
]


class AppUsageReport(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='usage_reports')
    date = models.DateField()
    total_screen_time = models.BigIntegerField(default=0)
    apps_data = models.JSONField(default=dict)
    hourly_data = models.JSONField(default=list)   # [{hour: 0, time_ms: 0}, ...]
    category_totals = models.JSONField(default=dict)   # {Games: ms, Social: ms, ...}
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [('device', 'date')]

    def __str__(self):
        return f'{self.device_id} {self.date}'


class BlockedAttempt(models.Model):
    REASON_CHOICES = [
        ('PARENT_BLOCKED', 'Parent Blocked'),
        ('DAILY_BUDGET_REACHED', 'Daily Budget Reached'),
        ('OUTSIDE_ALLOWED_HOURS', 'Outside Allowed Hours'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='blocked_attempts')
    package_name = models.CharField(max_length=255)
    app_name = models.CharField(max_length=255)
    timestamp = models.DateTimeField()
    reason = models.CharField(max_length=32, choices=REASON_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.package_name} @ {self.timestamp}'


class AppCategory(models.Model):
    """Curated mapping from package_name → semantic category.

    Source of truth used by the category resolver. Falls back to the
    Android system category and keyword heuristics when a package is
    not present here.
    """

    SOURCE_CHOICES = [
        ('manual', 'Manual'),
        ('seed', 'Seed'),
    ]

    package_name = models.CharField(max_length=255, primary_key=True)
    category = models.CharField(max_length=32, choices=CATEGORY_CHOICES)
    source = models.CharField(max_length=16, choices=SOURCE_CHOICES, default='seed')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'App categories'

    def __str__(self):
        return f'{self.package_name} → {self.category}'
