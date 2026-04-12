import uuid

from django.db import models

from start_app.models import Device


class AppUsageReport(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='usage_reports')
    date = models.DateField()
    total_screen_time = models.BigIntegerField(default=0)
    apps_data = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('device', 'date')]

    def __str__(self):
        return f'{self.device_id} {self.date}'


class BlockedAttempt(models.Model):
    REASON_CHOICES = [
        ('PARENT_BLOCKED', 'Parent Blocked'),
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
