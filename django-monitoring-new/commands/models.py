from django.db import models
from start_app.models import Device
import uuid

class Command(models.Model):
    TYPE_CHOICES = [
        ('BLOCK', 'Block App'),
        ('UNBLOCK', 'Unblock App'),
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
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.type} {self.app_name} - {self.status}"