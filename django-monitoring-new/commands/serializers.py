from rest_framework import serializers
from .models import Command, AppLimit, Routine, DeviceSchedule


class CommandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Command
        fields = ['id', 'type', 'package_name', 'app_name', 'reason', 'status', 'created_at']


class AppLimitSerializer(serializers.ModelSerializer):
    class Meta:
        model = AppLimit
        fields = [
            'id', 'package_name', 'app_name',
            'daily_minutes', 'allowed_start_hour', 'allowed_end_hour',
            'active', 'updated_at',
        ]


class RoutineSerializer(serializers.ModelSerializer):
    class Meta:
        model = Routine
        fields = ['id', 'name', 'rules', 'created_at', 'updated_at']


class DeviceScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeviceSchedule
        fields = [
            'id',
            'daily_minutes',
            'allowed_start_hour',
            'allowed_end_hour',
            'applies_to',
            'active',
            'updated_at',
        ]