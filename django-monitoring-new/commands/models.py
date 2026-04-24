from django.db import models
from start_app.models import Device
import uuid


class AppLimit(models.Model):
    """A per-app usage limit configured by the parent.

    Either a daily time budget (`daily_minutes`) or an allowed-hours window
    (`allowed_start_hour`..`allowed_end_hour`) — or both — can be set. At
    least one must be non-null for the limit to be meaningful; the API layer
    enforces that. `active=False` keeps a row around for history without it
    influencing the LIMITED state. One row per (device, package) — flipping
    a limit's settings is an UPSERT, not a new row.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='app_limits')
    package_name = models.CharField(max_length=255)
    app_name = models.CharField(max_length=255, blank=True, default='')
    daily_minutes = models.PositiveIntegerField(null=True, blank=True)
    allowed_start_hour = models.PositiveSmallIntegerField(null=True, blank=True)  # 0..23
    allowed_end_hour = models.PositiveSmallIntegerField(null=True, blank=True)    # 1..24 (24 = midnight)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('device', 'package_name')

    def __str__(self):
        return f"Limit {self.app_name or self.package_name} ({self.daily_minutes}m, {self.allowed_start_hour}-{self.allowed_end_hour})"


class Routine(models.Model):
    """A named, full-state snapshot of how apps should behave on a device.

    A routine captures the *complete* configuration the parent wants: every
    app mentioned in [rules] is set to the specified state, and every other
    non-allowed app on the device is reset to Allowed when the routine is
    applied. That "full state" semantic matches Apple Focus / Family Link
    and keeps tap-a-routine predictable ("this is exactly what I get").

    [rules] is a JSON array; each entry has:
      - package_name (required)
      - app_name (optional, human-readable)
      - state: ALLOWED | LIMITED | BLOCKED
      - reason: optional string, used on BLOCK
      - daily_minutes / allowed_start_hour / allowed_end_hour: for LIMITED
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='routines')
    name = models.CharField(max_length=64)
    rules = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('device', 'name')

    def __str__(self):
        return f'{self.name} ({len(self.rules) if isinstance(self.rules, list) else 0} rules)'


class Command(models.Model):
    TYPE_CHOICES = [
        ('BLOCK', 'Block App'),
        ('UNBLOCK', 'Unblock App'),
        ('SYNC_NOW', 'Sync Now'),
    ]
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('DONE', 'Done'),
        ('FAILED', 'Failed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='commands')
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    package_name = models.CharField(max_length=255)
    app_name = models.CharField(max_length=255, blank=True)
    # Why the parent issued this command (BLOCK only). Free-form short label so
    # we can evolve the preset list in the app without backend migrations.
    reason = models.CharField(max_length=64, blank=True, default='')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.type} {self.app_name} - {self.status}"