from django.urls import path

from . import views

app_name = 'psychiatrist'

urlpatterns = [
    # Wellbeing status (traffic light)
    path('status/<str:child_id>', views.status_for_child, name='status'),

    # Reports
    path('reports/parent/<str:parent_id>', views.reports_for_parent, name='reports-parent'),
    path('reports/child/<str:child_id>', views.reports_for_child, name='reports-child'),
    path('reports/generate', views.generate_report_now, name='report-generate'),
    path('reports/<uuid:report_id>', views.report_detail, name='report-detail'),
    path('reports/<uuid:report_id>/seen', views.mark_report_seen, name='report-seen'),

    # Nudges (warnings)
    path('warnings/parent/<str:parent_id>', views.warnings_for_parent, name='warnings-parent'),
    path('warnings/scan', views.scan_warnings_now, name='warning-scan'),
    path('warnings/<uuid:warning_id>/ack', views.acknowledge_warning, name='warning-ack'),

    # Mood check-in (child app)
    path('mood', views.mood_checkin, name='mood-checkin'),
    path('mood/today/<str:child_id>', views.mood_today, name='mood-today'),
    path('mood/<str:child_id>', views.mood_history, name='mood-history'),

    # Grounded Q&A
    path('ask', views.ask, name='ask'),

    # Signal refresh (scheduler / manual debug)
    path('signals/refresh', views.refresh_signals, name='signals-refresh'),
]
