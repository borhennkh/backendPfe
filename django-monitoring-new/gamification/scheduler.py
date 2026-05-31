"""
Scheduler jobs (spec Section 4) — designed to run via the
`gamification_cron` management command at 02:00 UTC.

Jobs:

  1. evaluate_sync_day_streak     — both apps opened same UTC day
  2. evaluate_family_vault_reminders — escalating push on stale COMPLETE vaults
  3. evaluate_streak_breaks       — break streaks idle > 2d (with grace)
  4. notify_parent_nudge          — daily kudos prompt if parent silent
  5. evaluate_kindness_chain      — daily kindness tally → BondToken (cap 3)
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
    Kudos,
    NotificationPolicy,
    OfflineGraceLog,
    Pairing,
    Role,
    StreakType,
    VaultStatus,
)
from .push import send_push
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
# Job 4 — Streak break with grace
# ---------------------------------------------------------------------------

def evaluate_streak_warnings(now=None) -> int:
    """Loss-aversion warning (Tier 2 / Phase H).

    Streaks break after ~2 days idle (see evaluate_streak_breaks). This job
    fires a "your streak breaks in a few hours!" warning during the late
    grace window — currently 36..47h idle — so the kid sees the alert with
    enough runway to save the streak.

    Idempotent inside one window: `last_warning_sent_at` is set so a streak
    only earns one warning per idle stretch. The flag clears the next time
    the streak is bumped (i.e. when the kid does an activity).
    """
    now = now or timezone.now()
    warned = 0
    qs = FamilyStreak.objects.filter(current_count__gt=0, broken_at__isnull=True)
    for streak in qs:
        if not streak.last_activity_at:
            continue
        idle = now - streak.last_activity_at
        # Warning window: 36..47h. Hits before the 48h break and gives the
        # kid most of an evening to save the streak.
        if not (timedelta(hours=36) <= idle < timedelta(hours=48)):
            continue
        # Skip if we've already warned during the current idle stretch.
        if (
            streak.last_warning_sent_at
            and streak.last_warning_sent_at > streak.last_activity_at
        ):
            continue
        policy, _ = NotificationPolicy.objects.get_or_create(pairing=streak.pairing)
        if not policy.can_send_nudge(now):
            continue
        # Dispatch the loss-aversion push via FCM (or stub-log in dev).
        policy.record_nudge()
        streak.last_warning_sent_at = now
        streak.save(update_fields=['last_warning_sent_at'])
        # Both parent and child get notified so either side can act.
        hours_left = max(1, int((timedelta(hours=48) - idle).total_seconds() / 3600))
        title = '⏰ Your streak is about to break!'
        body = (f"You've got about {hours_left}h to keep your "
                f'{streak.current_count}-day streak alive.')
        send_push(
            owner_id=streak.pairing.child_id,
            title=title, body=body,
            data={'kind': 'streak_warning', 'streak_type': streak.streak_type},
        )
        send_push(
            owner_id=streak.pairing.parent_id,
            title='Help save the streak',
            body=f"Your kid's {streak.current_count}-day {streak.streak_type} streak breaks in ~{hours_left}h.",
            data={'kind': 'streak_warning_parent', 'streak_type': streak.streak_type},
        )
        log.info(
            'streak-warning streak=%s type=%s idle=%s', streak.id, streak.streak_type, idle,
        )
        warned += 1
    return warned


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
        # Emit nudge via the push dispatcher (real FCM when configured,
        # stub-log otherwise — see gamification.push).
        policy.record_nudge()
        send_push(
            owner_id=pairing.parent_id,
            title='Send your kid some love',
            body='They did some great work today — a sticker or voice note goes a long way 💕',
            data={'kind': 'parent_nudge', 'pairing_id': pairing.pairing_id},
        )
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
        'streak_warnings': evaluate_streak_warnings(now),
        'streak_breaks': evaluate_streak_breaks(now),
        'parent_nudge': notify_parent_nudge(now),
        'kindness_chain': evaluate_kindness_chain(now),
    }
