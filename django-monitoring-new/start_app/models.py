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
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.child_name or self.device_id}"