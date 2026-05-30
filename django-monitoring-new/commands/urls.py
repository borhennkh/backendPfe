from django.urls import path
from . import views

urlpatterns = [
    path('create', views.create_command, name='create_command'),
    path('pending', views.get_pending_commands, name='get_pending_commands'),
    path('status', views.update_command_status, name='update_command_status'),
    path('blocked', views.get_blocked_apps, name='get_blocked_apps'),
    path('sync', views.request_sync, name='request_sync'),
    path('lock', views.lock_device, name='lock_device'),
    # Fixed paths MUST come before <str:device_id> — Django matches top-to-bottom
    # and the parameterized route would otherwise swallow 'upsert'/'clear' as device IDs.
    path('limits/upsert', views.upsert_limit, name='upsert_limit'),
    path('limits/clear', views.clear_limit, name='clear_limit'),
    path('limits/<str:device_id>', views.list_limits, name='list_limits'),
    path('rules/apply', views.apply_rules_direct, name='apply_rules_direct'),
    path('routines/upsert', views.upsert_routine, name='upsert_routine'),
    path('routines/delete', views.delete_routine, name='delete_routine'),
    path('routines/apply', views.apply_routine, name='apply_routine'),
    path('routines/<str:device_id>', views.list_routines, name='list_routines'),
    # Fixed paths before parameterised <device_id> — same ordering rule as limits/routines.
    path('schedule/upsert', views.upsert_device_schedule, name='upsert_device_schedule'),
    path('schedule/clear', views.clear_device_schedule, name='clear_device_schedule'),
    path('schedule/<str:device_id>', views.get_device_schedule, name='get_device_schedule'),
]