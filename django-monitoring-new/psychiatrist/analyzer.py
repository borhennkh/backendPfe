"""
Pattern analyzer — turns raw monitoring + gamification data into
deterministic numerical signals AND a Mistral-powered diagnosis.

Two entry points:

  collect_daily_signals(child_id, date) -> PatternSignal
      Aggregates AppUsageReport + TaskCompletion + Kudos from gamification
      for one calendar day. Idempotent (UPSERTs).

  generate_weekly_report(child_id, week_start, week_end) -> PsychiatristReport
      Builds a 7-day rollup, calls Mistral for a structured diagnosis,
      and persists it. Falls back to heuristic-only output when Mistral
      is unreachable so the parent app never sees a blank report.

  scan_for_warnings(child_id) -> list[PsychiatristWarning]
      Real-time red-flag detection. Runs cheap rule-based checks first,
      escalates ambiguous cases to Mistral only when worth the spend.
"""

from __future__ import annotations

import json
import logging
from datetime import date, datetime, timedelta
from typing import Iterable, Optional

from django.db.models import Avg, Count, Sum
from django.utils import timezone

from gamification.models import Kudos, Pairing, TaskCompletion
from reports.models import AppUsageReport, BlockedAttempt

from .mistral_client import MistralError, call_mistral, call_mistral_json
from .models import (
    PatternSignal,
    PsychiatristReport,
    PsychiatristWarning,
    ReportStatus,
    WarningSeverity,
)


log = logging.getLogger('psychiatrist.analyzer')


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_MS_PER_HOUR = 3_600_000

# Categories considered "education" vs other buckets (matches reports.categories)
EDU_CATEGORIES = {'Education'}
GAME_CATEGORIES = {'Games'}
SOCIAL_CATEGORIES = {'Social', 'Communication'}


# ---------------------------------------------------------------------------
# Signal harvest
# ---------------------------------------------------------------------------

def _safe_div(num: float, den: float) -> float:
    return float(num) / float(den) if den else 0.0


def _night_usage_ms(hourly_data: list[dict]) -> int:
    """Sum minutes spent in hours [21..23] and [0..5]."""
    if not hourly_data:
        return 0
    total = 0
    for entry in hourly_data:
        hour = int(entry.get('hour', -1))
        if hour < 0:
            continue
        if hour >= 21 or hour < 6:
            total += int(entry.get('time_ms', 0))
    return total


def collect_daily_signals(child_id: str, day: date) -> Optional[PatternSignal]:
    """Aggregate one calendar day for one child. Returns None if no data."""
    # Map child_id → device. We look up devices owned by the child app.
    # In this stack the Device.device_id ↔ ChildProfile mapping lives in core;
    # here we treat `child_id` as either the Device.id or the Device.child_name.
    from start_app.models import Device  # local to avoid bootstrap dependency
    device = (
        Device.objects.filter(child_name=child_id).first()
        or Device.objects.filter(device_id=child_id).first()
    )
    if device is None:
        log.debug('collect_daily_signals: no device for child=%s', child_id)
        return None

    report = AppUsageReport.objects.filter(device=device, date=day).first()
    blocked_count = BlockedAttempt.objects.filter(
        device=device, timestamp__date=day,
    ).count()

    total_ms = int(report.total_screen_time) if report else 0
    cat_totals: dict = (report.category_totals if report else {}) or {}
    hourly = (report.hourly_data if report else []) or []

    edu_ms = sum(int(v) for k, v in cat_totals.items() if k in EDU_CATEGORIES)
    games_ms = sum(int(v) for k, v in cat_totals.items() if k in GAME_CATEGORIES)
    social_ms = sum(int(v) for k, v in cat_totals.items() if k in SOCIAL_CATEGORIES)

    # Gamification-side stats for that day
    completions = TaskCompletion.objects.filter(
        child_id=child_id, created_at__date=day,
    )
    avg_eng = float(completions.aggregate(v=Avg('engagement_score'))['v'] or 0)
    activity_count = completions.count()

    kudos_count = Kudos.objects.filter(
        recipient_id=child_id, sent_at__date=day,
    ).count()
    coadv_count = completions.filter(co_adventure__isnull=False).count()

    pairing = Pairing.objects.filter(child_id=child_id).first()
    pairing_id = pairing.pairing_id if pairing else ''

    signal, _ = PatternSignal.objects.update_or_create(
        child_id=child_id, date=day,
        defaults={
            'pairing_id': pairing_id,
            'total_screen_time_ms': total_ms,
            'night_usage_ms': _night_usage_ms(hourly),
            'category_totals': cat_totals,
            'education_ratio': _safe_div(edu_ms, total_ms),
            'games_ratio': _safe_div(games_ms, total_ms),
            'social_ratio': _safe_div(social_ms, total_ms),
            'avg_engagement_score': round(avg_eng, 1),
            'activity_count': activity_count,
            'blocked_attempts': blocked_count,
            'kudos_received': kudos_count,
            'co_adventure_completions': coadv_count,
        },
    )
    return signal


def collect_signals_for_range(child_id: str, start: date, end: date) -> list[PatternSignal]:
    out = []
    d = start
    while d <= end:
        s = collect_daily_signals(child_id, d)
        if s:
            out.append(s)
        d += timedelta(days=1)
    return out


# ---------------------------------------------------------------------------
# Heuristic warning rules — cheap, deterministic, run on every signal refresh.
# ---------------------------------------------------------------------------

WARNING_RULES = []


def warning_rule(pattern_key: str):
    """Register a function as a warning rule."""
    def deco(fn):
        WARNING_RULES.append((pattern_key, fn))
        return fn
    return deco


@warning_rule('SLEEP_DISRUPTION')
def _rule_sleep(signals: list[PatternSignal]) -> Optional[dict]:
    # Two+ nights in past 5 with > 30 min usage between 21:00–06:00
    recent = signals[-5:]
    bad_nights = [s for s in recent if s.night_usage_ms > 30 * 60 * 1000]
    if len(bad_nights) >= 2:
        return {
            'severity': WarningSeverity.HIGH,
            'title': 'Late-night device use',
            'message': (
                f'{len(bad_nights)} of the last {len(recent)} nights had over '
                '30 minutes of device use between 9 PM and 6 AM, which can '
                'disrupt sleep quality.'
            ),
            'evidence': {
                'nights': [
                    {'date': str(s.date), 'minutes': round(s.night_usage_ms / 60000, 1)}
                    for s in bad_nights
                ],
            },
            'suggested_action': 'Try a device-free wind-down 60 minutes before bed.',
        }
    return None


@warning_rule('GAMING_SPIKE')
def _rule_gaming(signals: list[PatternSignal]) -> Optional[dict]:
    if len(signals) < 5:
        return None
    recent_3 = signals[-3:]
    older = signals[-7:-3] if len(signals) >= 7 else signals[:-3]
    if not older:
        return None
    avg_recent = sum(s.games_ratio for s in recent_3) / len(recent_3)
    avg_older = sum(s.games_ratio for s in older) / max(1, len(older))
    if avg_recent > 0.45 and avg_recent > avg_older * 1.5:
        return {
            'severity': WarningSeverity.MEDIUM,
            'title': 'Gaming usage rising sharply',
            'message': (
                'Game-app share has climbed from '
                f'{int(avg_older * 100)}% to {int(avg_recent * 100)}% '
                'of total screen time over the past few days.'
            ),
            'evidence': {'recent_ratio': round(avg_recent, 2), 'baseline_ratio': round(avg_older, 2)},
            'suggested_action': 'Consider proposing a Co-Adventure to redirect interest.',
        }
    return None


@warning_rule('EDU_ABANDONMENT')
def _rule_edu(signals: list[PatternSignal]) -> Optional[dict]:
    if len(signals) < 7:
        return None
    week = signals[-7:]
    avg_edu = sum(s.education_ratio for s in week) / 7.0
    if avg_edu < 0.05:
        return {
            'severity': WarningSeverity.LOW,
            'title': 'Educational engagement low',
            'message': (
                f'Less than {int(avg_edu * 100) + 1}% of screen time this week '
                'was spent on educational apps.'
            ),
            'evidence': {'edu_ratio': round(avg_edu, 2)},
            'suggested_action': 'Send a kudos when the next story or learning session starts.',
        }
    return None


@warning_rule('LOW_ENGAGEMENT')
def _rule_engagement(signals: list[PatternSignal]) -> Optional[dict]:
    recent = signals[-5:]
    if not recent:
        return None
    avg = sum(s.avg_engagement_score for s in recent if s.activity_count > 0) / max(1, sum(1 for s in recent if s.activity_count > 0))
    if avg and avg < 40:
        return {
            'severity': WarningSeverity.MEDIUM,
            'title': 'Activity engagement dropping',
            'message': (
                f'Average engagement on the last few activities was {avg:.0f}/100. '
                'This usually signals the child is going through the motions '
                'rather than really participating.'
            ),
            'evidence': {'avg_engagement_score': round(avg, 1)},
            'suggested_action': 'Switch up the activity type or try a Co-Adventure.',
        }
    return None


@warning_rule('BLOCKED_PERSISTENCE')
def _rule_blocked(signals: list[PatternSignal]) -> Optional[dict]:
    week = signals[-7:]
    total = sum(s.blocked_attempts for s in week)
    if total >= 10:
        return {
            'severity': WarningSeverity.LOW,
            'title': 'Frequent block-attempt activity',
            'message': (
                f'{total} blocked-app launch attempts this week. The child is '
                'trying to use disallowed apps; consider a conversation about why.'
            ),
            'evidence': {'attempts': total},
            'suggested_action': 'Open the LoveLocker for kudos history; affirmation can de-escalate.',
        }
    return None


def scan_for_warnings(child_id: str, *, lookback_days: int = 7) -> list[PsychiatristWarning]:
    end = timezone.now().date()
    start = end - timedelta(days=lookback_days - 1)
    signals = list(
        PatternSignal.objects.filter(
            child_id=child_id, date__gte=start, date__lte=end,
        ).order_by('date')
    )
    if not signals:
        return []
    pairing = Pairing.objects.filter(child_id=child_id).first()
    parent_id = pairing.parent_id if pairing else ''
    created: list[PsychiatristWarning] = []
    for pattern_key, fn in WARNING_RULES:
        finding = fn(signals)
        if not finding:
            continue
        # Suppress duplicate warnings: don't create another within 24h
        recent = PsychiatristWarning.objects.filter(
            child_id=child_id, pattern_key=pattern_key,
            created_at__gte=timezone.now() - timedelta(hours=24),
        ).exists()
        if recent:
            continue
        warning = PsychiatristWarning.objects.create(
            child_id=child_id, parent_id=parent_id, pattern_key=pattern_key,
            severity=finding['severity'],
            title=finding['title'], message=finding['message'],
            evidence=finding.get('evidence', {}),
            suggested_action=finding.get('suggested_action', ''),
        )
        created.append(warning)
    return created


# ---------------------------------------------------------------------------
# Weekly report — heuristics + Mistral
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = (
    "You are an empathetic family-wellbeing AI assistant for the SmartScreens "
    "Kids platform. You analyse a child's anonymised one-week behavioural "
    "summary and produce a concise parent-facing report. You are NOT a "
    "licensed clinician and you must never give a clinical diagnosis. "
    "Frame findings as observations, not labels. Use kind, plain language. "
    "Always end with two or three small, concrete actions the parent can try. "
    "Output strictly valid JSON matching the schema the user requests."
)


def _build_weekly_summary(signals: Iterable[PatternSignal]) -> dict:
    sigs = list(signals)
    if not sigs:
        return {}
    total_ms = sum(s.total_screen_time_ms for s in sigs)
    night_ms = sum(s.night_usage_ms for s in sigs)
    cat_rollup: dict[str, int] = {}
    for s in sigs:
        for k, v in (s.category_totals or {}).items():
            cat_rollup[k] = cat_rollup.get(k, 0) + int(v)
    avg_eng_vals = [s.avg_engagement_score for s in sigs if s.activity_count > 0]
    avg_eng = round(sum(avg_eng_vals) / len(avg_eng_vals), 1) if avg_eng_vals else 0
    return {
        'days_observed': len(sigs),
        'total_screen_hours': round(total_ms / _MS_PER_HOUR, 1),
        'night_use_hours': round(night_ms / _MS_PER_HOUR, 2),
        'avg_education_ratio': round(sum(s.education_ratio for s in sigs) / len(sigs), 2),
        'avg_games_ratio': round(sum(s.games_ratio for s in sigs) / len(sigs), 2),
        'avg_social_ratio': round(sum(s.social_ratio for s in sigs) / len(sigs), 2),
        'avg_engagement_score': avg_eng,
        'activity_count': sum(s.activity_count for s in sigs),
        'blocked_attempts': sum(s.blocked_attempts for s in sigs),
        'kudos_received': sum(s.kudos_received for s in sigs),
        'co_adventure_completions': sum(s.co_adventure_completions for s in sigs),
        'category_rollup_ms': cat_rollup,
    }


def _heuristic_report(metrics: dict) -> dict:
    """Fallback used when Mistral is not available."""
    themes = []
    actions = []

    if metrics.get('night_use_hours', 0) > 2:
        themes.append({
            'theme': 'Sleep window at risk',
            'severity': 'MEDIUM',
            'detail': (
                f'{metrics["night_use_hours"]}h of usage between 9 PM–6 AM '
                'this week. Late screens often delay sleep onset.'
            ),
        })
        actions.append('Set a daily wind-down reminder in the parent app.')

    if metrics.get('avg_games_ratio', 0) > 0.5:
        themes.append({
            'theme': 'Game-heavy diet',
            'severity': 'LOW',
            'detail': f'{int(metrics["avg_games_ratio"]*100)}% of screen time was games.',
        })
        actions.append('Create a Co-Adventure that rewards balance.')

    if metrics.get('avg_education_ratio', 0) < 0.10:
        themes.append({
            'theme': 'Low educational share',
            'severity': 'LOW',
            'detail': (
                f'Only {int(metrics["avg_education_ratio"]*100)}% of usage was '
                'educational.'
            ),
        })
        actions.append('Spotlight a story session — Story Architect picks up parent voice clips.')

    if metrics.get('avg_engagement_score', 0) and metrics['avg_engagement_score'] < 50:
        themes.append({
            'theme': 'Surface-level participation',
            'severity': 'LOW',
            'detail': (
                f'Activity engagement averaged {metrics["avg_engagement_score"]}/100 — '
                'suggests browsing rather than deep focus.'
            ),
        })

    if not themes:
        themes.append({
            'theme': 'Healthy week overall',
            'severity': 'INFO',
            'detail': 'No red-flag patterns detected this week.',
        })

    if not actions:
        actions = ['Send a kudos to keep momentum.', 'Try a new Co-Adventure together.']

    return {
        'themes': themes,
        'wellbeing_score': max(0, min(100, 100 - 15 * len([t for t in themes if t['severity'] != 'INFO']))),
        'actions': actions[:3],
        'generated_by': 'heuristic_fallback',
    }


REPORT_USER_TEMPLATE = """\
Here is one child's anonymised weekly behavioural summary. Produce a
parent-facing report.

WEEKLY METRICS:
{metrics_json}

Return a JSON object with this exact schema:

{{
  "headline": "<one sentence>",
  "wellbeing_score": <integer 0-100>,
  "themes": [
    {{"theme": "<short name>", "severity": "INFO|LOW|MEDIUM|HIGH",
      "detail": "<2-3 sentences explaining the pattern in plain language>"}}
  ],
  "strengths": ["<short bullet>", "<short bullet>"],
  "concerns": ["<short bullet>"],
  "actions": ["<concrete suggestion 1>", "<concrete suggestion 2>", "<concrete suggestion 3>"]
}}

Rules:
 - Never label the child with a clinical diagnosis.
 - At most 5 themes, at most 3 actions.
 - Severity HIGH only if multiple metrics point the same direction.
 - Use a warm, supportive parent-to-parent tone.
"""


def generate_weekly_report(child_id: str, week_start: date, week_end: date) -> PsychiatristReport:
    # Make sure daily signals exist for the whole window.
    collect_signals_for_range(child_id, week_start, week_end)
    signals = list(
        PatternSignal.objects.filter(
            child_id=child_id, date__gte=week_start, date__lte=week_end,
        ).order_by('date')
    )
    metrics = _build_weekly_summary(signals)

    pairing = Pairing.objects.filter(child_id=child_id).first()
    parent_id = pairing.parent_id if pairing else ''

    report = PsychiatristReport.objects.create(
        child_id=child_id, parent_id=parent_id,
        week_start=week_start, week_end=week_end,
        raw_metrics=metrics, status=ReportStatus.PENDING,
    )

    diagnosis: dict
    summary_md: str
    try:
        diagnosis = call_mistral_json(
            prompt=REPORT_USER_TEMPLATE.format(metrics_json=json.dumps(metrics, indent=2)),
            system=SYSTEM_PROMPT,
            temperature=0.2,
            max_tokens=900,
        )
        diagnosis['generated_by'] = 'mistral'
    except MistralError as exc:
        log.warning('Mistral unavailable, falling back: %s', exc)
        diagnosis = _heuristic_report(metrics)

    summary_md = _render_summary_markdown(diagnosis, metrics)
    report.diagnosis = diagnosis
    report.summary = summary_md
    report.status = ReportStatus.READY
    report.save(update_fields=['diagnosis', 'summary', 'status'])
    return report


def _render_summary_markdown(diagnosis: dict, metrics: dict) -> str:
    lines = []
    headline = diagnosis.get('headline')
    if headline:
        lines.append(f'## {headline}')
    score = diagnosis.get('wellbeing_score')
    if score is not None:
        lines.append(f'**Wellbeing snapshot:** {score}/100')
    lines.append('')
    lines.append('### What we saw')
    for theme in diagnosis.get('themes', []):
        sev = theme.get('severity', 'INFO')
        lines.append(f'- *{theme.get("theme", "")}* ({sev}): {theme.get("detail", "")}')
    strengths = diagnosis.get('strengths') or []
    if strengths:
        lines.append('')
        lines.append('### Bright spots')
        for s in strengths:
            lines.append(f'- {s}')
    concerns = diagnosis.get('concerns') or []
    if concerns:
        lines.append('')
        lines.append('### Things to watch')
        for c in concerns:
            lines.append(f'- {c}')
    lines.append('')
    lines.append('### Small steps to try')
    for a in diagnosis.get('actions', [])[:3]:
        lines.append(f'1. {a}')
    return '\n'.join(lines).strip()
