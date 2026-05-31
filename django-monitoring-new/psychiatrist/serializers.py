from rest_framework import serializers

from .models import (
    MoodCheckin,
    PatternSignal,
    PsychiatristReport,
    PsychiatristWarning,
    WellbeingStatus,
)


class PatternSignalSerializer(serializers.ModelSerializer):
    class Meta:
        model = PatternSignal
        fields = '__all__'


class PsychiatristReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = PsychiatristReport
        fields = '__all__'


class PsychiatristWarningSerializer(serializers.ModelSerializer):
    class Meta:
        model = PsychiatristWarning
        fields = '__all__'


class MoodCheckinSerializer(serializers.ModelSerializer):
    class Meta:
        model = MoodCheckin
        fields = ['id', 'child_id', 'date', 'mood', 'note', 'media_url', 'created_at']
        read_only_fields = ['id', 'created_at']


class WellbeingStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = WellbeingStatus
        fields = ['child_id', 'parent_id', 'tier', 'score', 'headline', 'domains', 'top_factors', 'updated_at']
