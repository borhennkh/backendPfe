from rest_framework import serializers

from .models import PatternSignal, PsychiatristReport, PsychiatristWarning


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
