"""REST surface for the Family Wellbeing companion.

Read-mostly for the parent; the child app posts mood check-ins. Heavy analysis
runs in the scheduler; these endpoints expose persisted results.
"""

import json
from datetime import date, timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from gamification.models import Pairing
from . import analyzer, wellbeing
from .mistral_client import MistralError, call_mistral
from .models import (
    MoodCheckin,
    PsychiatristReport,
    PsychiatristWarning,
    WellbeingStatus,
)
from .serializers import (
    MoodCheckinSerializer,
    PsychiatristReportSerializer,
    PsychiatristWarningSerializer,
    WellbeingStatusSerializer,
)


# ---------------------------------------------------------------------------
# Wellbeing status (traffic light)
# ---------------------------------------------------------------------------

@api_view(['GET'])
def status_for_child(request, child_id):
    st = WellbeingStatus.objects.filter(child_id=child_id).first()
    if not st:
        st = wellbeing.update_status(child_id)
    return Response(WellbeingStatusSerializer(st).data)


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
    """Body: { child_id, lookback_days? (default 7) }. Idempotent per ISO week."""
    child_id = request.data.get('child_id')
    if not child_id:
        return Response({'detail': 'child_id required'}, status=400)
    lookback = int(request.data.get('lookback_days', 7))
    end = timezone.now().date()
    start = end - timedelta(days=lookback - 1)
    report = analyzer.generate_weekly_report(child_id, start, end)
    return Response(PsychiatristReportSerializer(report).data, status=status.HTTP_201_CREATED)


# ---------------------------------------------------------------------------
# Nudges (formerly "warnings")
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
    created = analyzer.scan_for_nudges(child_id)
    return Response({
        'created': len(created),
        'warnings': PsychiatristWarningSerializer(created, many=True).data,
    })


# ---------------------------------------------------------------------------
# Mood check-in (posted by the child app)
# ---------------------------------------------------------------------------

@api_view(['POST'])
def mood_checkin(request):
    """Body: { child_id, mood (1..5), note?, media_url?, date? }"""
    child_id = request.data.get('child_id')
    mood = request.data.get('mood')
    if not child_id or mood is None:
        return Response({'detail': 'child_id and mood required'}, status=400)
    try:
        mood = max(1, min(5, int(mood)))
    except (TypeError, ValueError):
        return Response({'detail': 'mood must be 1..5'}, status=400)
    day_str = request.data.get('date')
    day = date.fromisoformat(day_str) if day_str else timezone.now().date()
    pairing = Pairing.objects.filter(child_id=child_id).first()
    checkin, _ = MoodCheckin.objects.update_or_create(
        child_id=child_id, date=day,
        defaults={
            'pairing_id': pairing.pairing_id if pairing else '',
            'mood': mood,
            'note': request.data.get('note', '') or '',
            'media_url': request.data.get('media_url', '') or '',
        },
    )
    # Fold the mood straight into today's signal + refresh the traffic light.
    analyzer.collect_daily_signals(child_id, day)
    wellbeing.update_status(child_id)
    return Response(MoodCheckinSerializer(checkin).data, status=201)


@api_view(['GET'])
def mood_history(request, child_id):
    days = int(request.query_params.get('days', 30))
    start = timezone.now().date() - timedelta(days=days - 1)
    qs = MoodCheckin.objects.filter(child_id=child_id, date__gte=start).order_by('date')
    return Response(MoodCheckinSerializer(qs, many=True).data)


@api_view(['GET'])
def mood_today(request, child_id):
    today = timezone.now().date()
    c = MoodCheckin.objects.filter(child_id=child_id, date=today).first()
    return Response({'checked_in': bool(c), 'mood': c.mood if c else None})


# ---------------------------------------------------------------------------
# Grounded "Ask" — parent Q&A over the child's own computed signals
# ---------------------------------------------------------------------------

ASK_SYSTEM = (
    "You are a warm family-wellbeing companion. Answer the parent's question "
    "using ONLY the anonymised wellbeing context provided. Be supportive and "
    "practical. You are not a clinician: never diagnose, label, or give medical "
    "advice; for serious concerns, gently suggest talking to a pediatrician or "
    "mental-health professional. Keep it to a few short, plain-language "
    "sentences and, where useful, one concrete suggestion."
)


@api_view(['POST'])
def ask(request):
    """Body: { child_id, question }. Grounded, guarded Q&A."""
    child_id = request.data.get('child_id')
    question = (request.data.get('question') or '').strip()
    if not child_id or not question:
        return Response({'detail': 'child_id and question required'}, status=400)
    st = wellbeing.compute_status(child_id)
    context = {
        'wellbeing_score': st['score'], 'tier': st['tier'],
        'domains': st['domains'], 'top_factors': st['top_factors'],
    }
    prompt = (
        f"WELLBEING CONTEXT (anonymised):\n{json.dumps(context, indent=2)}\n\n"
        f"PARENT QUESTION: {question[:500]}"
    )
    try:
        answer = call_mistral(prompt, system=ASK_SYSTEM, temperature=0.3, max_tokens=350)
    except MistralError:
        answer = (
            "I can't reach the assistant right now, but here's a general thought: "
            "the most reliable way to support your child is unhurried one-on-one "
            "time and an open, non-judgmental ear. If you're worried, your "
            "pediatrician is a good next step."
        )
    return Response({'answer': answer, 'context': context})


# ---------------------------------------------------------------------------
# Signal refresh (scheduler / manual)
# ---------------------------------------------------------------------------

@api_view(['POST'])
def refresh_signals(request):
    """Body: { child_id, date? (YYYY-MM-DD) }"""
    child_id = request.data.get('child_id')
    if not child_id:
        return Response({'detail': 'child_id required'}, status=400)
    day_str = request.data.get('date')
    d = date.fromisoformat(day_str) if day_str else timezone.now().date()
    signal = analyzer.collect_daily_signals(child_id, d)
    wellbeing.update_status(child_id)
    return Response({'date': str(d), 'created': bool(signal)})
