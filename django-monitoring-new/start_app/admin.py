from django.contrib import admin
from .models import Device

@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ('device_id', 'child_name', 'parent_id', 'device_model', 'is_online', 'is_active', 'last_seen')
    search_fields = ('device_id', 'child_name', 'parent_id')
