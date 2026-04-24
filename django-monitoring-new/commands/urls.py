from django.urls import path
from . import views

urlpatterns = [
    path('create', views.create_command, name='create_command'),
    path('pending', views.get_pending_commands, name='get_pending_commands'),
    path('status', views.update_command_status, name='update_command_status'),
    path('blocked', views.get_blocked_apps, name='get_blocked_apps'),
    path('sync', views.request_sync, name='request_sync'),
    path('limits/<str:device_id>', views.list_limits, name='list_limits'),
    path('limits/upsert', views.upsert_limit, name='upsert_limit'),
    path('limits/clear', views.clear_limit, name='clear_limit'),
    path('routines/<str:device_id>', views.list_routines, name='list_routines'),
    path('routines/upsert', views.upsert_routine, name='upsert_routine'),
    path('routines/delete', views.delete_routine, name='delete_routine'),
    path('routines/apply', views.apply_routine, name='apply_routine'),
]