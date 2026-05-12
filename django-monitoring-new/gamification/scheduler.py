"""
Scheduler jobs (spec Section 4) — designed to run via the
`gamification_cron` management command at 02:00 UTC.

Jobs:

  1. evaluate_sync_day_streak     — both apps opened same UTC day
  2. evaluate_family_vault_reminders — escalating push on stale COMPLETE vaults
  3. reset_influence_points       — Monday 00:00 UTC reset
  4. evaluate_streak_breaks       — break streaks idle > 2d (with grace)
  5. notify_parent_nudge          — daily kudos prompt if parent silent
  6. evaluate_kindness_chain      — daily kindness tally → BondToken (cap 3)
"""

from __future__ import annotations

import logging
from datetime import timedelta

from django.db.models import F
from django.utils import timezone

from .models import (
    FamilyStreak,
    FamilyVault,
    FamilyVaultContribution,
    InfluenceAccount,
    Kudos,
    NotificationPolicy,
    OfflineGraceLog,
    Pairing,
    Role,
    StreakType,
    VaultStatus,
    _current_week_of,
)
from .services import grant_bond_tokens, _bump_streak

log = logging.getLogger('gamification.scheduler')


# ---------------------------------------------------------------------------
# Job 1 — SYNC_DAY
# ---------------------------------------------------------------------------

def evaluate_sync_day_streak(now=None) -> int:
    now = now or timezone.now()
    today = now.date()
    counted = 0
    for pairing in Pairing.objects.filter(bonding_enabled=True):
        p_seen = pairing.last_parent_seen_at
        c_seen = pairing.last_child_seen_at
        if not (p_seen and c_seen):
            continue
        if p_seen.date() == today and c_seen.date() == today:
            _bump_streak(pairing, StreakType.SYNC_DAY)
            grant_bond_tokens(pairing.pairing_id, 2, pairing.parent_id, Role.PARENT)
            counted += 1
    log.info('sync-day streak bumped for %d pairings', counted)
    return counted


# ---------------------------------------------------------------------------
# Job 2 — Vault reminders
# ---------------------------------------------------------------------------

def evaluate_family_vault_reminders(now=None) -> int:
    """Escalating 24h/72h/7d reminders on COMPLETE vaults awaiting parent confirm."""
    now = now or timezone.now()
    queued = 0
    targets = FamilyVault.objects.filter(
        status=VaultStatus.COMPLETE, confirmed_at__isnull=True,
    )
    for vault in targets:
        age = now - (vault.completed_at or now)
        last = vault.last_reminder_sent_at
        should_send = False
        stage = None

        if age >= timedelta(days=7):
            stage = 'EXPIRY'
            should_send = True
        elif age >= timedelta(days=3):
            if not last or (now - last) >= timedelta(days=3):
                stage = '72H'
                should_send = True
        elif age >= timedelta(days=1):
            if not last or (now - last) >= timedelta(days=1):
                stage = '24H'
                should_send = True

        if not should_send:
            continue

        if stage == 'EXPIRY':
            # Spec: after 7d grant child 5 BondTokens consolation, mark EXPIRED.
            vault.status = VaultStatus.EXPIRED
            grant_bond_tokens(
                vault.pairing.pairing_id, 5,
                vault.pairing.child_id, Role.CHILD,
            )

        vault.last_reminder_sent_at = now
        vault.save(update_fields=['status', 'last_reminder_sent_at'])
        log.info('vault %s reminder stage=%s', vault.id, stage)
        queued += 1
    return queued


# ---------------------------------------------------------------------------
# Job 3 — Influence reset
# ---------------------------------------------------------------------------

def reset_influence_points(now=None) -> int:
    """Monday rollover. Creates a fresh InfluenceAccount row per parent."""
    now = now or timezone.now()
    if now.weekday() != 0:  # only Mondays — caller can also force
        return 0
    week = _current_week_of(now)
    parents = Pairing.objects.values_list('parent_id', flat=True).distinct()
    created = 0
    for pid in parents:
        _, was_created = InfluenceAccount.objects.get_or_create(
            parent_id=pid, week_of=week,
            defaults={'points': 0, 'spent_points': 0},
        )
        if was_created:
            created += 1
    log.info('influence reset: created %d new weekly accounts', created)
    return created


# ---------------------------------------------------------------------------
# Job 4 — Streak break with grace
# ---------------------------------------------------------------------------

def evaluate_streak_breaks(now=None) -> int:
    now = now or timezone.now()
    broken = 0
    qs = FamilyStreak.objects.filter(current_count__gt=0, broken_at__isnull=True)
    for streak in qs:
        if not streak.last_activity_at:
            continue
        idle = now - streak.last_activity_at
        if idle <= timedelta(days=2):
            continue
        # Grace: 1 missed day per 7. Look back 7 days.
        recent_grace = OfflineGraceLog.objects.filter(
            child_id=streak.pairing.child_id,
            missed_date__gte=(now - timedelta(days=7)).date(),
            grace_applied=True,
        ).count()
        if recent_grace == 0 and idle <= timedelta(days=3):
            # Apply grace for the missed day.
            OfflineGraceLog.objects.get_or_create(
                child_id=streak.pairing.child_id,
                missed_date=(streak.last_activity_at + timedelta(days=1)).date(),
                defaults={'grace_applied': True, 'resolved_at': now},
            )
            continue
        streak.broken_at = now
        streak.current_count = 0
        streak.save(update_fields=['broken_at', 'current_count'])
        broken += 1
    log.info('streak breaks: %d streaks reset', broken)
    return broken


# ---------------------------------------------------------------------------
# Job 5 — Parent nudge
# ---------------------------------------------------------------------------

def notify_parent_nudge(now=None) -> int:
    now = now or timezone.now()
    today = now.date()
    nudged = 0
    for pairing in Pairing.objects.filter(bonding_enabled=True):
        # Skip pairings where the parent already sent kudos today.
        already = Kudos.objects.filter(
            pairing=pairing, sender_role=Role.PARENT, sent_at__date=today,
        ).exists()
        if already:
            continue
        # Skip if child had zero activity.
        from .models import TaskCompletion  # local to avoid cycle
        had_activity = TaskCompletion.objects.filter(
            pairing=pairing, created_at__date=today,
        ).exists()
        if not had_activity:
            continue
        policy, _ = NotificationPolicy.objects.get_or_create(pairing=pairing)
        if not policy.can_send_nudge(now):
            continue
        # Emit nudge — in real life this calls a push gateway. Logged only.
        policy.record_nudge()
        log.info('nudge parent=%s pairing=%s', pairing.parent_id, pairing.pairing_id)
        nudged += 1
    return nudged


# ---------------------------------------------------------------------------
# Job 6 — Kindness Chain tally
# ---------------------------------------------------------------------------

def evaluate_kindness_chain(now=None) -> int:
    now = now or timezone.now()
    cutoff = now - timedelta(hours=24)
    counted = 0
    for pairing in Pairing.objects.filter(bonding_enabled=True):
        # KINDNESS_ACT = kudos sent OR gift seen OR thank-you. We approximate by
        # counting recent Kudos events.
        count_24h = Kudos.objects.filter(pairing=pairing, sent_at__gte=cutoff).count()
        if count_24h < 1:
            continue
        # +1 token per act, capped 3/day.
        today = now.date()
        tokens_today = FamilyVaultContribution.objects.filter(
            vault__pairing=pairing, created_at__date=today,
        ).count()
        remaining = max(0, 3 - tokens_today)
        if remaining > 0:
            grant_bond_tokens(pairing.pairing_id, remaining, pairing.parent_id, Role.PARENT)
            counted += 1
    return counted


# ---------------------------------------------------------------------------
# Top-level run-all
# ---------------------------------------------------------------------------

def run_all(now=None) -> dict:
    return {
        'sync_day': evaluate_sync_day_streak(now),
        'vault_reminders': evaluate_family_vault_reminders(now),
        'influence_reset': reset_influence_points(now),
        'streak_breaks': evaluate_streak_breaks(now),
        'parent_nudge': notify_parent_nudge(now),
        'kindness_chain': evaluate_kindness_chain(now),
    }
