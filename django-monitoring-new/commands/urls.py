from django.urls import path
from . import views

urlpatterns = [
    path('create', views.create_command, name='create_command'),
    path('pending', views.get_pending_commands, name='get_pending_commands'),
    path('status', views.update_command_status, name='update_command_status'),
    path('blocked', views.get_blocked_apps, name='get_blocked_apps'),
]