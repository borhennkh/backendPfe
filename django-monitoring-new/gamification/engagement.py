"""
Engagement Signal Layer — spec Section 6.

Computes a 0–100 EngagementScore from raw activity signals. Replaces
button-press verification with passive behavioural detection.

Bands enforced by callers:
  - score >= 70 → full reward
  - 40–69      → 50% reward
  - < 40       → 0 reward (no penalty)

Signals arrive from the client — a 12-year-old with Charles Proxy can
forge them. All scorers run through `_validate_signals` first; an
implausible payload returns score=0 with a SIGNAL_VALIDATION reason
that lands in the TaskCompletion.engagement_signals_json column for
audit.

The scoring weights are first-pass v1 defaults; an admin endpoint can
override them without a code deploy via the `ScoringConfig` singleton.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

log = logging.getLogger('gamification.engagement')


# ---------------------------------------------------------------------------
# Config (v1 defaults). Future iterations will load from DB so an admin
# can re-balance weights without redeploying.
# ---------------------------------------------------------------------------

DEFAULT_WPM_BY_AGE = {
    'TODDLER': 70,   # 4–6, parent reads aloud, slow pacing
    'JUNIOR':  130,  # 7–9
    'TWEEN':   180,  # 10–12
}

STORY_WEIGHTS = {
    'time_per_beat': 50,        # HIGH
    'moral_choice_variance': 30,  # MEDIUM
    'beat_revisit': 10,         # LOW positive
    'audio_interaction': 10,    # LOW positive
}

DRAWING_WEIGHTS = {
    'stroke_count': 30,         # HIGH (must clear floor)
    'canvas_coverage': 30,      # HIGH
    'active_drawing_time': 30,  # HIGH
    'tool_variety': 10,         # MEDIUM
}

FITNESS_WEIGHTS = {
    'rep_quality_ratio': 50,    # HIGH
    'session_duration': 40,     # HIGH
    'exercise_variety_bonus': 10,  # BONUS
}


def _clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


# ---------------------------------------------------------------------------
# Signal validation — server-side plausibility checks. Returns (ok, reason).
#
# Limits chosen to flag obvious forgeries while leaving real human play well
# under the threshold (a fast 10-yo can hit ~5 reps/sec on jumping jacks but
# not 50; a kid with a stylus might do 8 strokes/sec but not 80).
# ---------------------------------------------------------------------------

# Drawing
DRAW_MAX_STROKE_RATE_PER_SEC = 10        # >10 strokes/sec = scripted
DRAW_MAX_ACTIVE_SECONDS      = 1800      # >30min of "active drawing" = forgery
DRAW_MAX_STROKES             = 5000      # very generous human ceiling

# Fitness
FITNESS_MAX_REP_RATE_PER_SEC = 3.0       # >3 reps/sec = impossible for kids
FITNESS_MAX_SESSION_SECONDS  = 3600      # 1h workout cap
FITNESS_MAX_REPS             = 1000      # absurdity cap

# Story
STORY_MAX_BEATS              = 50        # spec session has ≤ ~30 beats
STORY_MAX_TOTAL_BEAT_SECONDS = 3600
STORY_MAX_AUDIO_INTERACTIONS = 50


def _validate_signals(activity_type: str, signals: dict) -> tuple[bool, str]:
    """Reject obviously-forged client signals.

    Returns (True, '') when plausible; (False, 'CODE: detail') otherwise.
    The code is opaque to the client but lands in the audit log so we can
    investigate cheating attempts later.
    """
    if not isinstance(signals, dict):
        return False, 'NOT_A_DICT'

    if activity_type == 'DRAWING':
        strokes = int(signals.get('stroke_count', 0) or 0)
        active = float(signals.get('active_drawing_seconds', 0) or 0)
        coverage = float(signals.get('canvas_coverage', 0) or 0)
        if strokes < 0 or strokes > DRAW_MAX_STROKES:
            return False, f'STROKES_OOB: {strokes}'
        if active < 0 or active > DRAW_MAX_ACTIVE_SECONDS:
            return False, f'ACTIVE_SECONDS_OOB: {active}'
        if coverage < 0 or coverage > 1:
            return False, f'COVERAGE_OOB: {coverage}'
        if active > 0 and strokes / active > DRAW_MAX_STROKE_RATE_PER_SEC:
            return False, f'STROKE_RATE_TOO_HIGH: {strokes}/{active}'
        # Coverage without strokes — a single mega-stroke can cover ~50%
        # of the canvas; >50% with <2 strokes is suspicious.
        if coverage > 0.50 and strokes < 2:
            return False, f'COVERAGE_WITHOUT_STROKES: cov={coverage} strokes={strokes}'

    elif activity_type == 'FITNESS':
        valid_reps = int(signals.get('valid_reps', 0) or 0)
        total_reps = int(signals.get('total_reps', 0) or 0)
        active = float(signals.get('session_active_seconds', 0) or 0)
        if valid_reps < 0 or total_reps < 0:
            return False, 'NEGATIVE_REPS'
        if valid_reps > total_reps:
            return False, f'VALID_GT_TOTAL: {valid_reps}>{total_reps}'
        if total_reps > FITNESS_MAX_REPS:
            return False, f'TOTAL_REPS_OOB: {total_reps}'
        if active < 0 or active > FITNESS_MAX_SESSION_SECONDS:
            return False, f'SESSION_OOB: {active}'
        if active > 0 and valid_reps / active > FITNESS_MAX_REP_RATE_PER_SEC:
            return False, f'REP_RATE_TOO_HIGH: {valid_reps}/{active}'

    elif activity_type == 'STORY':
        beats = signals.get('beats') or []
        if not isinstance(beats, list):
            return False, 'BEATS_NOT_LIST'
        if len(beats) > STORY_MAX_BEATS:
            return False, f'TOO_MANY_BEATS: {len(beats)}'
        total = 0.0
        for b in beats:
            if not isinstance(b, dict):
                return False, 'BEAT_NOT_DICT'
            t = float(b.get('time_seconds', 0) or 0)
            wc = int(b.get('word_count', 0) or 0)
            if t < 0 or wc < 0:
                return False, 'NEGATIVE_BEAT_FIELD'
            total += t
        if total > STORY_MAX_TOTAL_BEAT_SECONDS:
            return False, f'TOTAL_BEAT_SECONDS_OOB: {total}'
        audio = int(signals.get('audio_interactions', 0) or 0)
        if audio < 0 or audio > STORY_MAX_AUDIO_INTERACTIONS:
            return False, f'AUDIO_INTERACTIONS_OOB: {audio}'

    return True, ''


# ---------------------------------------------------------------------------
# Scorers — each returns (score 0–100, debug dict for audit log).
# ---------------------------------------------------------------------------

@dataclass
class ScoreResult:
    score: int
    signals: dict[str, Any]

    def as_dict(self) -> dict:
        return {'score': self.score, 'signals': self.signals}


def score_story(signals: dict, age_group: str = 'JUNIOR') -> ScoreResult:
    """Story engagement scoring.

    Expected signals:
      beats: list of { word_count: int, time_seconds: float, revisited: bool }
      moral_choices: list of strings (most recent first)
      audio_interactions: int  (count of ambient-audio adjustments)

    Note: an earlier version of the scorer compared `moral_choices` against
    a `last_choice_history` field the client never populated, so the
    variance branch always fell back to the neutral default. Removed —
    rebuilding history from prior TaskCompletion rows server-side would be
    a separate change. For now `variance_score` is a fixed neutral value
    that keeps the scoring formula intact without pretending to detect
    repetition.
    """
    beats = signals.get('beats') or []
    wpm = DEFAULT_WPM_BY_AGE.get(age_group, 130)

    # time_per_beat ------------------------------------------------------
    skipped = 0
    revisits = 0
    for beat in beats:
        word_count = max(1, int(beat.get('word_count', 0)))
        time_seconds = float(beat.get('time_seconds', 0))
        expected = (word_count / wpm) * 60.0
        if time_seconds < expected * 0.30:
            skipped += 1
        if beat.get('revisited'):
            revisits += 1

    if not beats:
        time_score = 0.0
    elif skipped > 3:
        time_score = 0.0
    else:
        time_score = 100.0 * (1.0 - skipped / max(1, len(beats)))

    # moral_choice_variance — neutral default until history is wired up.
    variance_score = 70.0

    # beat_revisit -------------------------------------------------------
    revisit_score = _clamp(revisits * 25.0, 0, 100)

    # audio_interaction --------------------------------------------------
    audio_score = _clamp(float(signals.get('audio_interactions', 0)) * 33.0, 0, 100)

    # weighted average ---------------------------------------------------
    total = (
        STORY_WEIGHTS['time_per_beat'] * time_score
        + STORY_WEIGHTS['moral_choice_variance'] * variance_score
        + STORY_WEIGHTS['beat_revisit'] * revisit_score
        + STORY_WEIGHTS['audio_interaction'] * audio_score
    ) / 100.0

    return ScoreResult(
        score=int(round(_clamp(total))),
        signals={
            'time_score': round(time_score, 1),
            'variance_score': round(variance_score, 1),
            'revisit_score': round(revisit_score, 1),
            'audio_score': round(audio_score, 1),
            'skipped_beats': skipped,
            'beat_count': len(beats),
        },
    )


def score_drawing(signals: dict, **_) -> ScoreResult:
    """Drawing engagement scoring.

    Expected signals:
      stroke_count: int
      canvas_coverage: float  (0..1)
      active_drawing_seconds: float
      tools_used: list[str]  (brush IDs / colour IDs)
    """
    stroke_count = int(signals.get('stroke_count', 0))
    coverage = float(signals.get('canvas_coverage', 0))
    active = float(signals.get('active_drawing_seconds', 0))
    tools = signals.get('tools_used') or []

    # HIGH-weight: hard floors then linear above
    if stroke_count < 15:
        stroke_score = 0.0
    else:
        stroke_score = _clamp((stroke_count - 15) / 50.0 * 100.0 + 50.0)

    if coverage < 0.20:
        coverage_score = 50.0 * (coverage / 0.20)
    else:
        coverage_score = _clamp(50.0 + (coverage - 0.20) / 0.50 * 50.0)

    if active < 90:
        active_score = active / 90.0 * 50.0
    else:
        active_score = _clamp(50.0 + (active - 90) / 240.0 * 50.0)

    variety_score = 100.0 if len(set(tools)) > 1 else 50.0

    total = (
        DRAWING_WEIGHTS['stroke_count'] * stroke_score
        + DRAWING_WEIGHTS['canvas_coverage'] * coverage_score
        + DRAWING_WEIGHTS['active_drawing_time'] * active_score
        + DRAWING_WEIGHTS['tool_variety'] * variety_score
    ) / 100.0

    return ScoreResult(
        score=int(round(_clamp(total))),
        signals={
            'stroke_score': round(stroke_score, 1),
            'coverage_score': round(coverage_score, 1),
            'active_score': round(active_score, 1),
            'variety_score': round(variety_score, 1),
            'stroke_count': stroke_count,
            'tools_count': len(set(tools)),
        },
    )


def score_fitness(signals: dict, **_) -> ScoreResult:
    """Fitness engagement scoring.

    Expected signals:
      valid_reps: int
      total_reps: int
      session_active_seconds: float
      exercise_type: str
      yesterday_exercise_type: str | None
    """
    valid = int(signals.get('valid_reps', 0))
    total = max(1, int(signals.get('total_reps', 1)))
    active = float(signals.get('session_active_seconds', 0))
    exercise_today = signals.get('exercise_type')
    exercise_yesterday = signals.get('yesterday_exercise_type')

    rep_ratio = valid / total
    if rep_ratio >= 0.80:
        rep_score = _clamp(80.0 + (rep_ratio - 0.80) * 100.0)
    else:
        rep_score = rep_ratio / 0.80 * 80.0

    if active < 180:
        duration_score = active / 180.0 * 70.0
    else:
        duration_score = _clamp(70.0 + (active - 180) / 420.0 * 30.0)

    variety_bonus = 0.0
    if exercise_today and exercise_yesterday and exercise_today != exercise_yesterday:
        variety_bonus = 100.0

    total_score = (
        FITNESS_WEIGHTS['rep_quality_ratio'] * rep_score
        + FITNESS_WEIGHTS['session_duration'] * duration_score
        + FITNESS_WEIGHTS['exercise_variety_bonus'] * variety_bonus
    ) / 100.0

    return ScoreResult(
        score=int(round(_clamp(total_score))),
        signals={
            'rep_score': round(rep_score, 1),
            'duration_score': round(duration_score, 1),
            'variety_bonus': round(variety_bonus, 1),
            'rep_ratio': round(rep_ratio, 2),
        },
    )


# ---------------------------------------------------------------------------
# Public façade
# ---------------------------------------------------------------------------

def compute_engagement(activity_type: str, signals: dict, age_group: str = 'JUNIOR') -> ScoreResult:
    # Gate the scorer behind a plausibility check — forged client signals
    # score 0 without going through any scorer, and the reason is logged
    # plus stored in the audit JSON for later analysis.
    ok, reason = _validate_signals(activity_type, signals)
    if not ok:
        log.warning('signal validation rejected: type=%s reason=%s', activity_type, reason)
        return ScoreResult(
            score=0,
            signals={'validation_rejected': reason, 'activity_type': activity_type},
        )

    if activity_type == 'STORY':
        return score_story(signals, age_group=age_group)
    if activity_type == 'DRAWING':
        return score_drawing(signals)
    if activity_type == 'FITNESS':
        return score_fitness(signals)
    return ScoreResult(score=0, signals={'error': f'unknown_activity_type:{activity_type}'})


def reward_band(score: int) -> float:
    """Returns the multiplier the reward flow should apply (1.0, 0.5, 0.0)."""
    if score >= 70:
        return 1.0
    if score >= 40:
        return 0.5
    return 0.0
