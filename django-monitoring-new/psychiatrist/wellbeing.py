"""
Wellbeing scoring engine.

Clinical philosophy:
  * Compare a child to *their own* rolling baseline, not population norms.
  * Score a few protective/risk *domains*, then blend into one explainable
    0..100 wellbeing score and a traffic-light tier.
  * Lead with strengths; surface concerns gently; escalate only on convergence.
  * Never diagnose.

All functions are pure where possible (operate on lists of PatternSignal) so
they're trivially testable without the DB.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Optional

from django.utils import timezone

from gamification.models import Pairing
from .models import (
    MoodCheckin,
    PatternSignal,
    WellbeingStatus,
    WellbeingTier,
)

# Recent window (how the child is *now*) vs baseline window (their normal).
RECENT_DAYS = 5
BASELINE_DAYS = 28

# Domain blend weights when mood data is present. Mood and sleep carry the most
# clinical weight; connection is the strongest protective buffer.
WEIGHTS = {
    'mood': 0.28,
    'sleep': 0.20,
    'connection': 0.20,
    'engagement': 0.12,
    'balance': 0.12,
    'calm': 0.08,
}

_MIN = 60_000  # ms per minute


def _avg(vals) -> Optional[float]:
    vals = [v for v in vals if v is not None]
    return sum(vals) / len(vals) if vals else None


def _clamp(x: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, x))


# ---------------------------------------------------------------------------
# Domain scores (0..100, higher = healthier). None = not enough data.
# ---------------------------------------------------------------------------

def _sleep_score(sigs: list[PatternSignal]) -> Optional[float]:
    if not sigs:
        return None
    night_min = _avg([s.night_usage_ms / _MIN for s in sigs]) or 0.0
    # 0–10 min/night is fine; every extra minute erodes the score.
    return _clamp(100 - max(0.0, night_min - 10) * 2.0)


def _balance_score(sigs: list[PatternSignal]) -> Optional[float]:
    if not sigs:
        return None
    games = _avg([s.games_ratio for s in sigs]) or 0.0
    good = (_avg([s.education_ratio for s in sigs]) or 0.0) + (_avg([s.creative_ratio for s in sigs]) or 0.0)
    fit = _avg([s.fitness_count for s in sigs]) or 0.0
    score = 70 + good * 60 + min(fit, 2) * 8 - max(0.0, games - 0.45) * 150
    return _clamp(score)


def _engagement_score(sigs: list[PatternSignal]) -> Optional[float]:
    vals = [s.avg_engagement_score for s in sigs if s.activity_count > 0]
    return _avg(vals)


def _connection_score(sigs: list[PatternSignal]) -> Optional[float]:
    vals = [s.connection_score for s in sigs]
    return _avg(vals)


def _calm_score(sigs: list[PatternSignal]) -> Optional[float]:
    if not sigs:
        return None
    return _clamp(100 - (_avg([s.frustration_score for s in sigs]) or 0.0))


def _mood_score(sigs: list[PatternSignal]) -> Optional[float]:
    vals = [s.mood_avg for s in sigs if s.mood_avg is not None]
    m = _avg(vals)
    if m is None:
        return None
    return _clamp((m - 1) / 4 * 100)


DOMAIN_FUNCS = {
    'mood': _mood_score,
    'sleep': _sleep_score,
    'connection': _connection_score,
    'engagement': _engagement_score,
    'balance': _balance_score,
    'calm': _calm_score,
}

DOMAIN_LABEL = {
    'mood': 'Mood', 'sleep': 'Sleep & rhythm', 'connection': 'Connection',
    'engagement': 'Engagement', 'balance': 'Balanced play', 'calm': 'Calm',
}


def domain_scores(recent: list[PatternSignal]) -> dict:
    """Per-domain 0..100 score (or None) for the recent window."""
    return {k: (round(v, 1) if (v := fn(recent)) is not None else None)
            for k, fn in DOMAIN_FUNCS.items()}


def baseline_scores(baseline: list[PatternSignal]) -> dict:
    return domain_scores(baseline)


def blended_score(domains: dict) -> int:
    """Weighted blend of available domains, renormalised over what's present."""
    num = den = 0.0
    for k, w in WEIGHTS.items():
        v = domains.get(k)
        if v is not None:
            num += v * w
            den += w
    if den == 0:
        return 70  # neutral default when we know nothing yet
    return int(round(num / den))


def tier_for(score: int, *, safety: bool) -> str:
    if safety:
        return WellbeingTier.REACH_OUT
    if score >= 80:
        return WellbeingTier.THRIVING
    if score >= 62:
        return WellbeingTier.STEADY
    if score >= 45:
        return WellbeingTier.WATCH
    return WellbeingTier.REACH_OUT


def top_factors(domains: dict, base: dict) -> list[dict]:
    """Rank domains by how far below their own baseline (or below 60) they are."""
    out = []
    for k, v in domains.items():
        if v is None:
            continue
        b = base.get(k)
        delta = (v - b) if b is not None else None
        out.append({
            'domain': k,
            'label': DOMAIN_LABEL[k],
            'score': v,
            'baseline': round(b, 1) if b is not None else None,
            'trend': ('down' if (delta is not None and delta <= -8)
                      else 'up' if (delta is not None and delta >= 8) else 'flat'),
        })
    # Worst first (lowest score, biggest negative trend).
    out.sort(key=lambda d: (d['score'], 0 if d['trend'] == 'down' else 1))
    return out


# ---------------------------------------------------------------------------
# Status computation (the traffic light)
# ---------------------------------------------------------------------------

def _window(child_id: str, days: int) -> list[PatternSignal]:
    end = timezone.now().date()
    start = end - timedelta(days=days - 1)
    return list(
        PatternSignal.objects.filter(child_id=child_id, date__gte=start, date__lte=end).order_by('date')
    )


def compute_status(child_id: str, *, safety: bool = False) -> dict:
    recent = _window(child_id, RECENT_DAYS)
    baseline = _window(child_id, BASELINE_DAYS)
    doms = domain_scores(recent)
    base = baseline_scores(baseline)
    score = blended_score(doms)
    factors = top_factors(doms, base)
    tier = tier_for(score, safety=safety)
    headline = _headline(tier, factors)
    return {
        'score': score, 'tier': tier, 'domains': doms,
        'baseline': base, 'top_factors': factors, 'headline': headline,
    }


def _headline(tier: str, factors: list[dict]) -> str:
    if tier == WellbeingTier.THRIVING:
        return 'Doing really well this week'
    if tier == WellbeingTier.STEADY:
        return 'Steady — a healthy balance overall'
    worst = factors[0]['label'].lower() if factors else 'a few areas'
    if tier == WellbeingTier.WATCH:
        return f'Worth a gentle look at {worst}'
    return f'Time to check in — {worst} needs attention'


def update_status(child_id: str, *, safety: bool = False) -> WellbeingStatus:
    pairing = Pairing.objects.filter(child_id=child_id).first()
    parent_id = pairing.parent_id if pairing else ''
    st = compute_status(child_id, safety=safety)
    status, _ = WellbeingStatus.objects.update_or_create(
        child_id=child_id,
        defaults={
            'parent_id': parent_id,
            'tier': st['tier'],
            'score': st['score'],
            'headline': st['headline'],
            'domains': st['domains'],
            'top_factors': st['top_factors'],
        },
    )
    return status


# ---------------------------------------------------------------------------
# Helpers reused by the nudge engine + reports
# ---------------------------------------------------------------------------

def recent_and_baseline(child_id: str):
    return _window(child_id, RECENT_DAYS), _window(child_id, BASELINE_DAYS)


def recent_mood(child_id: str, days: int = RECENT_DAYS) -> Optional[float]:
    end = timezone.now().date()
    start = end - timedelta(days=days - 1)
    vals = list(
        MoodCheckin.objects.filter(child_id=child_id, date__gte=start, date__lte=end)
        .values_list('mood', flat=True)
    )
    return _avg(vals)
