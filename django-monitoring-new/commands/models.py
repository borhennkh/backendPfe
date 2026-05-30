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


class DeviceSchedule(models.Model):
    """Global daily usage schedule for a device.

    Controls two independent constraints:
    1. Daily cap (daily_minutes): total screen time allowed per day.
    2. Active hours window (allowed_start_hour..allowed_end_hour): outside this
       window the device should be inaccessible.

    Both can be set independently. applies_to scopes the schedule to all days,
    weekdays only, or weekends only. The child agent fetches this via
    GET /commands/schedule/<device_id> and enforces it locally.
    """

    APPLIES_ALL      = 'all'
    APPLIES_WEEKDAYS = 'weekdays'
    APPLIES_WEEKENDS = 'weekends'
    APPLIES_CHOICES  = [
        (APPLIES_ALL,      'All days'),
        (APPLIES_WEEKDAYS, 'Weekdays only'),
        (APPLIES_WEEKENDS, 'Weekends only'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.OneToOneField(
        Device, on_delete=models.CASCADE, related_name='schedule'
    )
    daily_minutes       = models.PositiveIntegerField(null=True, blank=True)  # null = no cap
    allowed_start_hour  = models.PositiveSmallIntegerField(null=True, blank=True)  # 0..23
    allowed_end_hour    = models.PositiveSmallIntegerField(null=True, blank=True)  # 1..24
    applies_to          = models.CharField(
        max_length=16, choices=APPLIES_CHOICES, default=APPLIES_ALL
    )
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        parts = []
        if self.daily_minutes:
            parts.append(f'{self.daily_minutes}m/day')
        if self.allowed_start_hour is not None and self.allowed_end_hour is not None:
            parts.append(f'{self.allowed_start_hour}h-{self.allowed_end_hour}h')
        label = ', '.join(parts) if parts else 'no limits'
        return f'Schedule({self.device_id}: {label})'


class Command(models.Model):
    TYPE_CHOICES = [
        ('BLOCK', 'Block App'),
        ('UNBLOCK', 'Unblock App'),
        ('SYNC_NOW', 'Sync Now'),
        ('LOCK_DEVICE', 'Lock Device'),
    ]
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('DONE', 'Done'),
        ('FAILED', 'Failed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='commands')
    type = models.CharField(max_length=15, choices=TYPE_CHOICES)
    package_name = models.CharField(max_length=255)
    app_name = models.CharField(max_length=255, blank=True)
    # Why the parent issued this command (BLOCK only). Free-form short label so
    # we can evolve the preset list in the app without backend migrations.
    reason = models.CharField(max_length=64, blank=True, default='')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.type} {self.app_name} - {self.status}"