from django.contrib import admin

from .models import AppCategory, AppUsageReport, BlockedAttempt

admin.site.register(AppUsageReport)
admin.site.register(BlockedAttempt)


@admin.register(AppCategory)
class AppCategoryAdmin(admin.ModelAdmin):
    list_display = ('package_name', 'category', 'source', 'updated_at')
    list_filter = ('category', 'source')
    search_fields = ('package_name',)
