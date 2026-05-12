from django.urls import path

from . import views

urlpatterns = [
    path('app-usage', views.post_app_usage, name='post_app_usage'),
    path('blocked-attempt', views.post_blocked_attempt, name='post_blocked_attempt'),
    path('daily/<str:device_id>', views.get_daily_reports, name='get_daily_reports'),
    path('blocked-attempts/<str:device_id>', views.get_blocked_attempts, name='get_blocked_attempts'),
    path('today-summary/<str:device_id>', views.get_today_summary, name='get_today_summary'),
    path('app-usage-detail/<str:device_id>', views.get_app_usage_detail, name='get_app_usage_detail'),
]
