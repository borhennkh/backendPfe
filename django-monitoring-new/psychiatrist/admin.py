from django.contrib import admin

from .models import PatternSignal, PsychiatristReport, PsychiatristWarning

for model in (PatternSignal, PsychiatristReport, PsychiatristWarning):
    admin.site.register(model)
