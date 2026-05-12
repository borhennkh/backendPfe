from django.db import models
import uuid

class Device(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device_id = models.CharField(max_length=255, unique=True)
    child_name = models.CharField(max_length=255, blank=True, null=True)
    parent_id = models.CharField(max_length=255)
    device_model = models.CharField(max_length=255, blank=True, default='')
    is_online = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    installed_apps = models.JSONField(default=list)
    # Enforcement-capability flags reported by the device on every heartbeat.
    # Null = unknown (legacy device that hasn't upgraded yet). A False value
    # means the kid has revoked that permission — surface it to the parent.
    usage_access_granted = models.BooleanField(null=True, default=None)
    accessibility_enabled = models.BooleanField(null=True, default=None)
    battery_ignored = models.BooleanField(null=True, default=None)
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.child_name or self.device_id}"