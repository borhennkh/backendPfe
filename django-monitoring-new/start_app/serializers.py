from rest_framework import serializers
from .models import Device

class DeviceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Device
        fields = [
            'id',
            'device_id',
            'child_name',
            'parent_id',
            'device_model',
            'is_online',
            'is_active',
            'created_at',
            'last_seen',
        ]