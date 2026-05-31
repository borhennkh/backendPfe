"""
Signal harvest + nudge engine + weekly digest for the Wellbeing companion.

  collect_daily_signals(child_id, date) -> PatternSignal
      One idempotent daily snapshot (monitoring + gamification + mood).

  scan_for_nudges(child_id) -> list[PsychiatristWarning]
      Baseline-relative observations + safety escalation; refreshes status.

  generate_weekly_report(child_id, start, end) -> PsychiatristReport
      Idempotent weekly digest. Anonymised AI synthesis with heuristic fallback.
"""

from __future__ import annotations

import json
import logging
from datetime import date, timedelta
from typing import Optional

from django.db.models import Avg
from django.utils import timezone

from gamification.models import Kudos, Pairing, TaskCompletion
from reports.models import AppUsageReport, BlockedAttempt

from . import wellbeing
from .mistral_client import MistralError, call_mistral_json
from .models import (
    MoodCheckin,
    PatternSignal,
    PsychiatristReport,
    PsychiatristWarning,
    ReportStatus,
    WarningSeverity,
)

log = logging.getLogger('psychiatrist.analyzer')

_MS_PER_HOUR = 3_600_000
_MIN = 60_000

EDU_CATEGORIES = {'Education', 'Educational', 'Learning'}
GAME_CATEGORIES = {'Games', 'Gaming'}
SOCIAL_CATEGORIES = {'Social', 'Communication'}
CREATIVE_CATEGORIES = {'Creativity', 'Creative', 'Art', 'Music'}


def _safe_div(num: float, den: float) -> float:
    return float(num) / float(den) if den else 0.0


def _night_usage_ms(hourly_data: list[dict]) -> int:
    total = 0
    for entry in hourly_data or []:
        hour = int(entry.get('hour', -1))
        if hour < 0:
            continue
        if hour >= 21 or hour < 6:
            total += int(entry.get('time_ms', 0))
    return total


def _resolve_device(child_id: str):
    """Bridge the app's child_id (a child *profile* id) to a monitoring Device.

    The app opens the screen with the child's profile id, but Devices are keyed
    by device_id and owned by parent_id. We resolve via the Pairing → parent_id,
    falling back to legacy direct matches.
    """
    from start_app.models import Device
    dev = (
        Device.objects.filter(device_id=child_id).first()
        or Device.objects.filter(child_name=child_id).first()
    )
    if dev:
        return dev
    pairing = Pairing.objects.filter(child_id=child_id).first()
    if not pairing:
        return None
    return (
        Device.objects.filter(parent_id=pairing.parent_id, is_active=True).order_by('-last_seen').first()
        or Device.objects.filter(parent_id=pairing.parent_id).order_by('-last_seen').first()
    )


def collect_daily_signals(child_id: str, day: date) -> Optional[PatternSignal]:
    pairing = Pairing.objects.filter(child_id=child_id).first()
    pairing_id = pairing.pairing_id if pairing else ''
    device = _resolve_device(child_id)

    # ── Monitoring side (device-keyed) ──────────────────────────────────
    total_ms = 0
    cat_totals: dict = {}
    hourly: list = []
    blocked_count = 0
    if device is not None:
        report = AppUsageReport.objects.filter(device=device, date=day).first()
        if report:
            total_ms = int(report.total_screen_time or 0)
            cat_totals = report.category_totals or {}
            hourly = report.hourly_data or []
        blocked_count = BlockedAttempt.objects.filter(device=device, timestamp__date=day).count()

    edu_ms = sum(int(v) for k, v in cat_totals.items() if k in EDU_CATEGORIES)
    games_ms = sum(int(v) for k, v in cat_totals.items() if k in GAME_CATEGORIES)
    social_ms = sum(int(v) for k, v in cat_totals.items() if k in SOCIAL_CATEGORIES)
    creative_ms = sum(int(v) for k, v in cat_totals.items() if k in CREATIVE_CATEGORIES)

    # ── Gamification side (child_id-keyed) ──────────────────────────────
    completions = TaskCompletion.objects.filter(child_id=child_id, created_at__date=day)
    avg_eng = float(completions.aggregate(v=Avg('engagement_score'))['v'] or 0)
    activity_count = completions.count()
    fitness_count = completions.filter(activity_type='FITNESS').count()
    kudos_count = Kudos.objects.filter(recipient_id=child_id, sent_at__date=day).count()
    coadv_count = completions.filter(co_adventure__isnull=False).count()

    # Denied app-time requests are a small frustration signal (from the Shop).
    denied = 0
    if pairing:
        try:
            from gamification.models import TimePurchase
            denied = TimePurchase.objects.filter(
                pairing=pairing, status='DENIED', requested_at__date=day,
            ).count()
        except Exception:
            denied = 0

    connection = min(100.0, kudos_count * 15 + coadv_count * 30)
    frustration = min(100.0, blocked_count * 12 + denied * 20)

    # ── Child's own voice ───────────────────────────────────────────────
    checkin = MoodCheckin.objects.filter(child_id=child_id, date=day).first()
    mood_avg = float(checkin.mood) if checkin else None

    # Nothing at all happened today and no mood — skip (keeps baselines honest).
    if device is None and activity_count == 0 and kudos_count == 0 and mood_avg is None:
        return None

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
            'creative_ratio': _safe_div(creative_ms, total_ms),
            'avg_engagement_score': round(avg_eng, 1),
            'activity_count': activity_count,
            'fitness_count': fitness_count,
            'kudos_received': kudos_count,
            'co_adventure_completions': coadv_count,
            'connection_score': round(connection, 1),
            'blocked_attempts': blocked_count,
            'frustration_score': round(frustration, 1),
            'mood_avg': mood_avg,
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
# Nudge engine — baseline-relative, gentle, with conversation starters.
# Each rule returns a finding dict or None.
# ---------------------------------------------------------------------------

NUDGE_RULES = []


def nudge_rule(pattern_key: str):
    def deco(fn):
        NUDGE_RULES.append((pattern_key, fn))
        return fn
    return deco


def _mean(vals):
    vals = [v for v in vals if v is not None]
    return sum(vals) / len(vals) if vals else None


@nudge_rule('MOOD_DECLINE')
def _r_mood(ctx) -> Optional[dict]:
    r, b = ctx['recent_mood'], ctx['baseline_mood']
    if r is None:
        return None
    if r <= 2.0 or (b is not None and r <= b - 1.0):
        sev = WarningSeverity.HIGH if r <= 1.7 else WarningSeverity.MEDIUM
        return {
            'severity': sev,
            'title': 'Mood has dipped',
            'message': (
                f"Your child's self-reported mood has been averaging {r:.1f}/5 "
                f"recently{'' if b is None else f', down from their usual {b:.1f}'}. "
                'A run of low check-ins is worth a gentle, no-pressure conversation.'
            ),
            'evidence': {'recent_mood': round(r, 1), 'baseline_mood': round(b, 1) if b else None},
            'suggested_action': 'Make some unhurried one-on-one time today — a walk, a snack, no agenda.',
            'conversation_starter': '"I noticed you seemed a bit low lately. I\'m here — want to tell me about your day?"',
        }
    return None


@nudge_rule('SLEEP_DISRUPTION')
def _r_sleep(ctx) -> Optional[dict]:
    recent = ctx['recent']
    bad = [s for s in recent if s.night_usage_ms > 30 * _MIN]
    if len(bad) >= 2:
        return {
            'severity': WarningSeverity.MEDIUM,
            'title': 'Late-night screen use',
            'message': (
                f'{len(bad)} of the last {len(recent)} nights had over 30 minutes '
                'of device use between 9 PM and 6 AM. Late screens push back sleep, '
                'and sleep is the biggest lever for a child\'s mood.'
            ),
            'evidence': {'nights': [{'date': str(s.date), 'minutes': round(s.night_usage_ms / _MIN, 1)} for s in bad]},
            'suggested_action': 'Agree a screen-free wind-down 60 minutes before bed; park devices outside the bedroom.',
            'conversation_starter': '"Let\'s figure out a cosy bedtime routine together — what would help you wind down?"',
        }
    return None


@nudge_rule('WITHDRAWAL')
def _r_withdraw(ctx) -> Optional[dict]:
    r = _mean([s.activity_count for s in ctx['recent']])
    b = _mean([s.activity_count for s in ctx['baseline']])
    if r is not None and b and b >= 1.0 and r <= b * 0.4:
        return {
            'severity': WarningSeverity.MEDIUM,
            'title': 'Pulling back from activities',
            'message': (
                'Participation in stories, drawing and movement has dropped well '
                'below normal this week. Sudden withdrawal can reflect low energy, '
                'stress, or simply boredom — worth a curious check-in.'
            ),
            'evidence': {'recent_daily_activities': round(r, 1), 'baseline_daily_activities': round(b, 1)},
            'suggested_action': 'Invite (don\'t require) a shared activity — propose a Co-Adventure they\'d enjoy.',
            'conversation_starter': '"Want to do something together? You pick — drawing, a story, or something silly."',
        }
    return None


@nudge_rule('CONNECTION_DROP')
def _r_connection(ctx) -> Optional[dict]:
    r = _mean([s.connection_score for s in ctx['recent']])
    b = _mean([s.connection_score for s in ctx['baseline']])
    if r is not None and b and b >= 20 and r <= b * 0.5:
        return {
            'severity': WarningSeverity.LOW,
            'title': 'Less connection lately',
            'message': (
                'Kudos and shared adventures have been quieter than usual. Warm '
                'parent-child connection is the strongest protector of wellbeing.'
            ),
            'evidence': {'recent_connection': round(r, 1), 'baseline_connection': round(b, 1)},
            'suggested_action': 'Send a kudos today, or open the Surprise Cubby with a little note.',
            'conversation_starter': '"I was thinking about you today — here\'s a little something."',
        }
    return None


@nudge_rule('FRUSTRATION_RISE')
def _r_frustration(ctx) -> Optional[dict]:
    total = sum(s.blocked_attempts for s in ctx['recent'])
    if total >= 8:
        return {
            'severity': WarningSeverity.LOW,
            'title': 'Bumping into limits often',
            'message': (
                f'{total} attempts to open blocked apps in the last few days. '
                'Frequent friction can signal a rule that no longer fits, or an '
                'app they really want to talk about.'
            ),
            'evidence': {'blocked_attempts': total},
            'suggested_action': 'Ask what they\'re trying to reach and why; revisit limits together so they feel heard.',
            'conversation_starter': '"I saw a few apps are getting in your way. Which one matters most to you, and why?"',
        }
    return None


@nudge_rule('GAMING_DOMINANCE')
def _r_gaming(ctx) -> Optional[dict]:
    recent, baseline = ctx['recent'], ctx['baseline']
    if len(recent) < 3:
        return None
    r = _mean([s.games_ratio for s in recent]) or 0.0
    b = _mean([s.games_ratio for s in baseline]) or 0.0
    if r > 0.5 and (b == 0 or r > b * 1.4):
        return {
            'severity': WarningSeverity.LOW,
            'title': 'Play has tilted heavily to games',
            'message': (
                f'Games made up {int(r * 100)}% of screen time recently'
                f"{'' if b == 0 else f' (usually around {int(b * 100)}%)'}. "
                'A little rebalancing toward creative and active play supports mood.'
            ),
            'evidence': {'recent_games_ratio': round(r, 2), 'baseline_games_ratio': round(b, 2)},
            'suggested_action': 'Propose a Co-Adventure or a drawing/story session as an easy alternative.',
            'conversation_starter': '"Your games look fun! Want to show me, and then make something together after?"',
        }
    return None


def _safety_finding(ctx) -> Optional[dict]:
    """Escalation tier: only on convergence of serious signals."""
    rm = ctx['recent_mood']
    very_low_mood = rm is not None and rm <= 1.6
    withdrawn = (_mean([s.activity_count for s in ctx['recent']]) or 0) <= (
        (_mean([s.activity_count for s in ctx['baseline']]) or 0) * 0.4)
    sleep_bad = len([s for s in ctx['recent'] if s.night_usage_ms > 30 * _MIN]) >= 2
    converged = very_low_mood and (withdrawn or sleep_bad)
    if not converged:
        return None
    return {
        'severity': WarningSeverity.CRITICAL,
        'title': 'Several signs point the same way — consider reaching out',
        'message': (
            'Over the last few days your child\'s mood check-ins have been '
            'consistently low alongside other changes. This is not a diagnosis, '
            'but it is a moment to slow down, connect, and — if it continues or '
            'you feel worried — talk with your pediatrician or a mental-health '
            'professional. You know your child best.'
        ),
        'evidence': {'recent_mood': round(rm, 1) if rm else None, 'withdrawn': withdrawn, 'sleep_disrupted': sleep_bad},
        'suggested_action': (
            'Spend gentle, unstructured time together today. If low mood, sleep or '
            'withdrawal persist beyond a week, contact your pediatrician. If you '
            'ever believe your child may be at risk of harming themselves, seek '
            'help immediately via your local emergency number or a crisis line.'
        ),
        'conversation_starter': '"I love you, and I\'ve noticed things feel heavy lately. I\'m here for whatever you\'re feeling — we\'ll face it together."',
        'is_safety': True,
    }


def scan_for_nudges(child_id: str) -> list[PsychiatristWarning]:
    recent, baseline = wellbeing.recent_and_baseline(child_id)
    if not recent:
        return []
    ctx = {
        'recent': recent,
        'baseline': baseline,
        'recent_mood': wellbeing.recent_mood(child_id, wellbeing.RECENT_DAYS),
        'baseline_mood': wellbeing.recent_mood(child_id, wellbeing.BASELINE_DAYS),
    }
    pairing = Pairing.objects.filter(child_id=child_id).first()
    parent_id = pairing.parent_id if pairing else ''

    findings = []
    safety = _safety_finding(ctx)
    if safety:
        findings.append(('SAFETY_CONVERGENCE', safety))
    for key, fn in NUDGE_RULES:
        f = fn(ctx)
        if f:
            findings.append((key, f))

    created: list[PsychiatristWarning] = []
    for pattern_key, finding in findings:
        recent_dupe = PsychiatristWarning.objects.filter(
            child_id=child_id, pattern_key=pattern_key,
            created_at__gte=timezone.now() - timedelta(hours=24),
        ).exists()
        if recent_dupe:
            continue
        created.append(PsychiatristWarning.objects.create(
            child_id=child_id, parent_id=parent_id, pattern_key=pattern_key,
            severity=finding['severity'], title=finding['title'], message=finding['message'],
            evidence=finding.get('evidence', {}),
            suggested_action=finding.get('suggested_action', ''),
            conversation_starter=finding.get('conversation_starter', ''),
            is_safety=finding.get('is_safety', False),
        ))

    wellbeing.update_status(child_id, safety=safety is not None)
    return created


# Backwards-compatible alias (older callers / tests).
scan_for_warnings = scan_for_nudges


# ---------------------------------------------------------------------------
# Weekly digest — anonymised AI synthesis with heuristic fallback.
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = (
    "You are a warm, supportive family-wellbeing companion for a parenting app. "
    "You read an anonymised weekly behavioural summary of one child and write a "
    "short, kind, parent-facing note. You are NOT a clinician and must NEVER "
    "give a diagnosis, label, or medical/medication advice. Frame everything as "
    "gentle observations and conversation starters, tailored to the child's age "
    "group. Always lead with what is going well. If signals are concerning, "
    "encourage the parent to connect and, only when it seems serious, to consider "
    "talking to a pediatrician or mental-health professional — never alarmist. "
    "Output strictly valid JSON matching the requested schema."
)

REPORT_USER_TEMPLATE = """\
Anonymised weekly summary for one child (age group: {age_group}). No names or
identifiers are included.

WELLBEING SCORE (0-100): {score}  TIER: {tier}
DOMAIN SCORES (0-100, higher is healthier; null = no data): {domains_json}
WEEKLY METRICS: {metrics_json}

Return a JSON object with EXACTLY this schema:
{{
  "headline": "<one warm sentence>",
  "wellbeing_score": {score},
  "strengths": ["<2-3 specific positives, lead with these>"],
  "themes": [
    {{"theme": "<short name>", "severity": "INFO|LOW|MEDIUM|HIGH",
      "detail": "<2-3 plain sentences; an observation, never a diagnosis>"}}
  ],
  "conversation_starters": ["<a gentle, age-appropriate thing to say>"],
  "actions": ["<concrete, app-tied suggestion>", "<another>", "<another>"]
}}

Rules: never diagnose or label; at most 4 themes and 3 actions; warm parent-to-
parent tone; HIGH severity only if several signals agree.
"""


def _heuristic_report(metrics: dict, status: dict) -> dict:
    doms = status['domains']
    factors = status['top_factors']
    strengths, themes, actions, starters = [], [], [], []

    for f in factors:
        if f['score'] is not None and f['score'] >= 75:
            strengths.append(f"{f['label']} looks healthy ({int(f['score'])}/100).")
    if not strengths:
        strengths.append('Your child is showing up and engaging day to day.')

    for f in factors:
        if f['score'] is None or f['score'] >= 60:
            continue
        sev = 'MEDIUM' if f['score'] < 45 else 'LOW'
        themes.append({'theme': f['label'], 'severity': sev,
                       'detail': f"{f['label']} is running lower than usual this week ({int(f['score'])}/100)."})
        if f['domain'] == 'sleep':
            actions.append('Set a gentle wind-down reminder and keep devices out of the bedroom.')
            starters.append('"What would make bedtime feel cosier for you?"')
        elif f['domain'] == 'connection':
            actions.append('Send a kudos or plan a small Co-Adventure together.')
            starters.append('"Want to do something just the two of us this week?"')
        elif f['domain'] == 'mood':
            actions.append('Carve out unhurried one-on-one time, no agenda.')
            starters.append('"I\'m here if you ever want to talk about how you\'re feeling."')

    if not themes:
        themes.append({'theme': 'Healthy week overall', 'severity': 'INFO',
                       'detail': 'No notable changes from your child\'s normal patterns this week.'})
    if not actions:
        actions = ['Send a kudos to keep the momentum.', 'Try a new Co-Adventure together.']
    if not starters:
        starters = ['"What was the best part of your week?"']

    return {
        'headline': status['headline'],
        'wellbeing_score': status['score'],
        'strengths': strengths[:3],
        'themes': themes[:4],
        'conversation_starters': starters[:3],
        'actions': actions[:3],
        'generated_by': 'heuristic',
    }


def _build_weekly_metrics(signals) -> dict:
    sigs = list(signals)
    if not sigs:
        return {}
    total_ms = sum(s.total_screen_time_ms for s in sigs)
    night_ms = sum(s.night_usage_ms for s in sigs)
    eng = [s.avg_engagement_score for s in sigs if s.activity_count > 0]
    moods = [s.mood_avg for s in sigs if s.mood_avg is not None]
    return {
        'days_observed': len(sigs),
        'total_screen_hours': round(total_ms / _MS_PER_HOUR, 1),
        'night_use_hours': round(night_ms / _MS_PER_HOUR, 2),
        'avg_education_ratio': round(_mean([s.education_ratio for s in sigs]) or 0, 2),
        'avg_creative_ratio': round(_mean([s.creative_ratio for s in sigs]) or 0, 2),
        'avg_games_ratio': round(_mean([s.games_ratio for s in sigs]) or 0, 2),
        'avg_engagement_score': round(sum(eng) / len(eng), 1) if eng else 0,
        'fitness_sessions': sum(s.fitness_count for s in sigs),
        'activity_count': sum(s.activity_count for s in sigs),
        'blocked_attempts': sum(s.blocked_attempts for s in sigs),
        'kudos_received': sum(s.kudos_received for s in sigs),
        'co_adventure_completions': sum(s.co_adventure_completions for s in sigs),
        'avg_mood': round(sum(moods) / len(moods), 1) if moods else None,
        'mood_checkins': len(moods),
    }


def generate_weekly_report(child_id: str, week_start: date, week_end: date) -> PsychiatristReport:
    collect_signals_for_range(child_id, week_start, week_end)
    signals = list(
        PatternSignal.objects.filter(child_id=child_id, date__gte=week_start, date__lte=week_end).order_by('date')
    )
    metrics = _build_weekly_metrics(signals)
    status = wellbeing.compute_status(child_id)

    pairing = Pairing.objects.filter(child_id=child_id).first()
    parent_id = pairing.parent_id if pairing else ''
    age_group = pairing.age_group if pairing else 'JUNIOR'

    report, _ = PsychiatristReport.objects.update_or_create(
        child_id=child_id, week_start=week_start,
        defaults={'parent_id': parent_id, 'week_end': week_end,
                  'raw_metrics': metrics, 'status': ReportStatus.PENDING},
    )

    try:
        findings = call_mistral_json(
            prompt=REPORT_USER_TEMPLATE.format(
                age_group=age_group, score=status['score'], tier=status['tier'],
                domains_json=json.dumps(status['domains']),
                metrics_json=json.dumps(metrics, indent=2),
            ),
            system=SYSTEM_PROMPT, temperature=0.3, max_tokens=900,
        )
        findings['generated_by'] = 'mistral'
    except MistralError as exc:
        log.warning('Mistral unavailable, using heuristic: %s', exc)
        findings = _heuristic_report(metrics, status)

    report.diagnosis = findings
    report.summary = _render_summary_markdown(findings)
    report.status = ReportStatus.READY
    report.save(update_fields=['diagnosis', 'summary', 'status', 'updated_at'])
    return report


def _render_summary_markdown(f: dict) -> str:
    lines = []
    if f.get('headline'):
        lines.append(f"## {f['headline']}")
    if f.get('wellbeing_score') is not None:
        lines.append(f"**Wellbeing snapshot:** {f['wellbeing_score']}/100")
    if f.get('strengths'):
        lines += ['', '### What\'s going well']
        lines += [f'- {s}' for s in f['strengths']]
    if f.get('themes'):
        lines += ['', '### Gentle observations']
        for t in f['themes']:
            lines.append(f"- *{t.get('theme','')}* ({t.get('severity','INFO')}): {t.get('detail','')}")
    if f.get('conversation_starters'):
        lines += ['', '### Ways to bring it up']
        lines += [f'- {c}' for c in f['conversation_starters']]
    if f.get('actions'):
        lines += ['', '### Small steps to try']
        lines += [f'{i+1}. {a}' for i, a in enumerate(f['actions'][:3])]
    return '\n'.join(lines).strip()
