"""REST surface for the AI Psychiatrist.

Read-mostly. The actual diagnosis happens asynchronously via the
scheduler / management command; these endpoints expose the persisted
results to the parent app.
"""

from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from . import analyzer
from .models import PsychiatristReport, PsychiatristWarning
from .serializers import (
    PsychiatristReportSerializer,
    PsychiatristWarningSerializer,
)


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------

@api_view(['GET'])
def reports_for_parent(request, parent_id):
    qs = PsychiatristReport.objects.filter(parent_id=parent_id).order_by('-week_start')[:20]
    return Response(PsychiatristReportSerializer(qs, many=True).data)


@api_view(['GET'])
def reports_for_child(request, child_id):
    qs = PsychiatristReport.objects.filter(child_id=child_id).order_by('-week_start')[:20]
    return Response(PsychiatristReportSerializer(qs, many=True).data)


@api_view(['GET'])
def report_detail(request, report_id):
    report = get_object_or_404(PsychiatristReport, id=report_id)
    return Response(PsychiatristReportSerializer(report).data)


@api_view(['POST'])
def mark_report_seen(request, report_id):
    report = get_object_or_404(PsychiatristReport, id=report_id)
    if not report.seen_by_parent:
        report.seen_by_parent = True
        report.seen_at = timezone.now()
        report.save(update_fields=['seen_by_parent', 'seen_at'])
    return Response(PsychiatristReportSerializer(report).data)


@api_view(['POST'])
def generate_report_now(request):
    """Force a report run — useful for testing or 'Generate now' button.

    Body: { child_id: str, lookback_days?: int (default 7) }
    """
    child_id = request.data.get('child_id')
    if not child_id:
        return Response({'detail': 'child_id required'}, status=400)
    lookback = int(request.data.get('lookback_days', 7))
    end = timezone.now().date()
    start = end - timedelta(days=lookback - 1)
    report = analyzer.generate_weekly_report(child_id, start, end)
    return Response(PsychiatristReportSerializer(report).data, status=status.HTTP_201_CREATED)


# ---------------------------------------------------------------------------
# Warnings
# ---------------------------------------------------------------------------

@api_view(['GET'])
def warnings_for_parent(request, parent_id):
    qs = PsychiatristWarning.objects.filter(parent_id=parent_id).order_by('-created_at')
    only_open = request.query_params.get('only_open', 'true').lower() == 'true'
    if only_open:
        qs = qs.filter(acknowledged=False)
    return Response(PsychiatristWarningSerializer(qs[:50], many=True).data)


@api_view(['POST'])
def acknowledge_warning(request, warning_id):
    w = get_object_or_404(PsychiatristWarning, id=warning_id)
    if not w.acknowledged:
        w.acknowledged = True
        w.acknowledged_at = timezone.now()
        w.save(update_fields=['acknowledged', 'acknowledged_at'])
    return Response(PsychiatristWarningSerializer(w).data)


@api_view(['POST'])
def scan_warnings_now(request):
    """Body: { child_id }"""
    child_id = request.data.get('child_id')
    if not child_id:
        return Response({'detail': 'child_id required'}, status=400)
    created = analyzer.scan_for_warnings(child_id)
    return Response({
        'created': len(created),
        'warnings': PsychiatristWarningSerializer(created, many=True).data,
    })


# ---------------------------------------------------------------------------
# Daily refresh (called by scheduler)
# ---------------------------------------------------------------------------

@api_view(['POST'])
def refresh_signals(request):
    """Body: { child_id, date? (YYYY-MM-DD) }"""
    child_id = request.data.get('child_id')
    if not child_id:
        return Response({'detail': 'child_id required'}, status=400)
    day_str = request.data.get('date')
    if day_str:
        from datetime import date
        d = date.fromisoformat(day_str)
    else:
        d = timezone.now().date()
    signal = analyzer.collect_daily_signals(child_id, d)
    return Response({'date': str(d), 'created': bool(signal)})
