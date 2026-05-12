from django.urls import path

from . import views

app_name = 'psychiatrist'

urlpatterns = [
    # Reports
    path('reports/parent/<str:parent_id>', views.reports_for_parent, name='reports-parent'),
    path('reports/child/<str:child_id>', views.reports_for_child, name='reports-child'),
    path('reports/<uuid:report_id>', views.report_detail, name='report-detail'),
    path('reports/<uuid:report_id>/seen', views.mark_report_seen, name='report-seen'),
    path('reports/generate', views.generate_report_now, name='report-generate'),

    # Warnings
    path('warnings/parent/<str:parent_id>', views.warnings_for_parent, name='warnings-parent'),
    path('warnings/<uuid:warning_id>/ack', views.acknowledge_warning, name='warning-ack'),
    path('warnings/scan', views.scan_warnings_now, name='warning-scan'),

    # Signal refresh (used by scheduler / manual debug)
    path('signals/refresh', views.refresh_signals, name='signals-refresh'),
]
