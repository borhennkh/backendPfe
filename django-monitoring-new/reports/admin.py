from django.contrib import admin

from .models import AppUsageReport, BlockedAttempt

admin.site.register(AppUsageReport)
admin.site.register(BlockedAttempt)
