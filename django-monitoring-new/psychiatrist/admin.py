from django.contrib import admin

from .models import (
    MoodCheckin,
    PatternSignal,
    PsychiatristReport,
    PsychiatristWarning,
    WellbeingStatus,
)

for model in (
    PatternSignal, PsychiatristReport, PsychiatristWarning,
    MoodCheckin, WellbeingStatus,
):
    admin.site.register(model)
