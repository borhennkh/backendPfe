from django.contrib import admin
from .models import Command, AppLimit, Routine

@admin.register(Command)
class CommandAdmin(admin.ModelAdmin):
    list_display = ('type', 'app_name', 'package_name', 'device', 'status', 'created_at')
    list_filter = ('type', 'status')
    search_fields = ('package_name', 'app_name')


@admin.register(AppLimit)
class AppLimitAdmin(admin.ModelAdmin):
    list_display = ('app_name', 'package_name', 'device', 'daily_minutes',
                    'allowed_start_hour', 'allowed_end_hour', 'active', 'updated_at')
    list_filter = ('active',)
    search_fields = ('package_name', 'app_name')


@admin.register(Routine)
class RoutineAdmin(admin.ModelAdmin):
    list_display = ('name', 'device', 'updated_at')
    search_fields = ('name',)
