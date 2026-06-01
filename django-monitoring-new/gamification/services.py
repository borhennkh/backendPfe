"""Business logic for the v2 gamification surface.

Kept separate from views so unit tests can import without DRF.
All side-effecting calls use atomic blocks where the spec demands DB-level
guarantees (gift caps, power-log uniqueness, vault completion).
"""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from typing import Optional

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone

import hashlib as _hashlib
import random as _random

from .models import (
    ChildAchievement,
    ChildDailyQuest,
    CoAdventure,
    CoAdventureStatus,
    Currency,
    CurrencyLedger,
    CustomTask,
    CustomTaskClaim,
    CustomTaskFrequency,
    DEFAULT_TIME_PASS_MODE,
    FamilyStreak,
    FamilyVault,
    FamilyVaultContribution,
    GiftStatus,
    Kudos,
    KudosType,
    LedgerSource,
    NotificationPolicy,
    Pairing,
    ParentAvatar,
    PITY_GEM_THRESHOLD,
    Prize,
    PrizeRedemption,
    PrizeRedemptionStatus,
    RepeatActivityCounter,
    Role,
    SafetyStatus,
    StreakType,
    SurpriseGift,
    TaskCompletion,
    TimePassMode,
    TimePassPolicy,
    TimePurchase,
    TimePurchaseStatus,
    VaultStatus,
    VoiceClip,
    WEEKLY_CAPS,
)


# ---------------------------------------------------------------------------
# Currency Ledger primitives — single source of truth for Stars/Gems balance.
#
# Every grant or spend writes one ledger row. Wallet = SUM(delta) per
# (pairing, currency). Weekly cap = SUM(positive deltas since Monday 00:00 UTC).
#
# grant_currency() respects weekly caps; the actually-granted amount can be
# less than requested when the kid has already hit the cap that week.
#
# spend_currency() takes a row-level lock on the Pairing row so two concurrent
# spend attempts can't both pass the balance check (fixes WP-2 double-spend).
# ---------------------------------------------------------------------------

def _week_start(now=None):
    """Monday 00:00 UTC of the week containing `now`."""
    now = now or timezone.now()
    monday = now - timedelta(days=now.weekday())
    return monday.replace(hour=0, minute=0, second=0, microsecond=0)


def _ledger_balance(pairing, currency):
    """Authoritative wallet balance for one currency. SUM(delta) on the ledger."""
    return (
        CurrencyLedger.objects
        .filter(pairing=pairing, currency=currency)
        .aggregate(s=Sum('delta'))['s']
        or 0
    )


def weekly_earned(pairing, currency, now=None):
    """Total positive grants of this currency since Monday 00:00 UTC."""
    return (
        CurrencyLedger.objects
        .filter(
            pairing=pairing, currency=currency,
            delta__gt=0, created_at__gte=_week_start(now),
        )
        .aggregate(s=Sum('delta'))['s']
        or 0
    )


def remaining_weekly_quota(pairing, currency, now=None):
    """How much more of `currency` can be granted to this pairing this week.

    Returns None when the currency is uncapped (e.g. BondTokens)."""
    cap = WEEKLY_CAPS.get(currency)
    if cap is None:
        return None
    return max(0, cap - weekly_earned(pairing, currency, now))


def grant_currency(
    pairing,
    currency: str,
    amount: int,
    source: str,
    source_id: str = '',
    idempotency_key=None,
    metadata=None,
):
    """Capped, idempotent grant. Returns the actual amount credited.

    * If `idempotency_key` matches a prior row, returns its delta (no
      double-credit). This is the fix for WP-4.
    * If the weekly cap is reached, returns 0 (and does not write a row).
      This is the fix for WP-1.
    * If the cap leaves only partial room, the grant is capped to fit.
    """
    if amount <= 0 or pairing is None:
        return 0

    if idempotency_key:
        prior = CurrencyLedger.objects.filter(idempotency_key=idempotency_key).first()
        if prior:
            return prior.delta

    quota = remaining_weekly_quota(pairing, currency)
    actual = amount if quota is None else min(amount, quota)
    if actual <= 0:
        return 0

    CurrencyLedger.objects.create(
        pairing=pairing,
        currency=currency,
        delta=actual,
        source=source,
        source_id=str(source_id) if source_id else '',
        idempotency_key=idempotency_key,
        metadata=metadata or {},
    )
    # Achievement check — covers all star/gem-threshold badges. Idempotent
    # so the few extra calls per event are cheap.
    try:
        evaluate_achievements(pairing)
    except Exception:
        # Achievements are decorative; never let an evaluation bug block a grant.
        log_module = __import__('logging').getLogger('gamification')
        log_module.exception('evaluate_achievements failed for pairing %s', pairing.pairing_id)
    return actual


def spend_currency(
    pairing,
    currency: str,
    amount: int,
    source: str,
    source_id: str = '',
    idempotency_key=None,
    metadata=None,
):
    """Atomic balance-checked spend. Returns the ledger row created.

    Raises ValidationError on insufficient balance. The Pairing row is
    locked for the duration so concurrent spends serialize — fixes WP-2.
    """
    if amount <= 0:
        raise ValidationError('Spend amount must be positive.')
    if pairing is None:
        raise ValidationError('Unknown pairing.')

    with transaction.atomic():
        # Lock the pairing row → serializes any other spend on the same kid.
        locked = Pairing.objects.select_for_update().get(pk=pairing.pk)

        if idempotency_key:
            prior = CurrencyLedger.objects.filter(idempotency_key=idempotency_key).first()
            if prior:
                return prior

        balance = _ledger_balance(locked, currency)
        if balance < amount:
            raise ValidationError(f'Not enough {currency}.')

        return CurrencyLedger.objects.create(
            pairing=locked,
            currency=currency,
            delta=-amount,
            source=source,
            source_id=str(source_id) if source_id else '',
            idempotency_key=idempotency_key,
            metadata=metadata or {},
        )


# ---------------------------------------------------------------------------
# Child level system (Tier 2 / Phase F) — derived purely from lifetime Stars
# earned. No state to maintain; every kid at the same level sees the same
# title + cosmetic unlock list. The curve is gentle early then widens so the
# kid feels frequent level-ups in their first weeks then meaningful slower
# progression later.
#
# Formula: level = floor( sqrt(lifetime_stars / 10) )
#   stars   0..9    -> level 0   (Sprout)
#   stars  10..39   -> level 1
#   stars  40..89   -> level 2
#   stars  90..159  -> level 3
#   stars 160..249  -> level 4
#   stars 250..359  -> level 5  (top tier with a unique unlock)
# Beyond level 5 the kid keeps levelling for the number but no new unlocks.
# ---------------------------------------------------------------------------

import math as _math   # local alias to avoid polluting the module namespace

LEVEL_TITLES = {
    0: ('Sprout',           '🌱'),
    1: ('Curious Explorer', '🔍'),
    2: ('Story Apprentice', '📖'),
    3: ('Creative Spark',   '🎨'),
    4: ('Brave Adventurer', '🦁'),
    5: ('Family Champion',  '🏆'),
}


def _level_from_stars(lifetime_stars: int) -> int:
    if lifetime_stars <= 0:
        return 0
    return int(_math.floor(_math.sqrt(lifetime_stars / 10.0)))


def _stars_for_level(level: int) -> int:
    """Inverse of _level_from_stars — minimum lifetime stars to reach `level`."""
    return level * level * 10


def child_level(pairing_id: str) -> dict:
    """Headline level info for the kid's UI.

    {
      level: 3,
      title: "Creative Spark",
      emoji: "🎨",
      lifetime_stars: 142,
      stars_into_level: 52,        # 142 - 90 (level-3 floor)
      stars_to_next_level: 18,     # 160 (level-4 floor) - 142
      unlocks: [
        {level:1, title:"...", emoji:"🔍"},
        {level:2, title:"...", emoji:"📖"},
        {level:3, title:"...", emoji:"🎨"},
      ],
    }
    """
    score = child_score(pairing_id)
    lifetime = int(score.get('stars', 0))
    level = _level_from_stars(lifetime)
    floor_stars = _stars_for_level(level)
    next_floor = _stars_for_level(level + 1)
    title, emoji = LEVEL_TITLES.get(level, (f'Level {level}', '⭐'))
    unlocks = [
        {'level': lv, 'title': t, 'emoji': e}
        for lv, (t, e) in sorted(LEVEL_TITLES.items())
        if lv <= level and lv > 0
    ]
    return {
        'level': level,
        'title': title,
        'emoji': emoji,
        'lifetime_stars': lifetime,
        'stars_into_level': max(0, lifetime - floor_stars),
        'stars_to_next_level': max(0, next_floor - lifetime),
        'unlocks': unlocks,
    }


# ---------------------------------------------------------------------------
# Achievement catalog (Tier 2 / Phase G) — definitions live in code so a new
# badge ships without a DB migration. Per-pairing unlock state lives in
# ChildAchievement. Evaluation is idempotent (re-running after an unlock is
# a no-op) and runs after every grant / streak bump / co-adventure verify
# / vault confirm so the kid sees the toast within seconds of the trigger.
# ---------------------------------------------------------------------------

ACHIEVEMENTS = [
    {'key': 'FIRST_STAR',      'title': 'First Star',       'emoji': '⭐',
     'description': 'Earn your very first Star.',
     'condition': ('LIFETIME_STARS_GTE', 1)},
    {'key': 'STARS_100',       'title': 'Star Collector',   'emoji': '✨',
     'description': 'Earn 100 Stars in total.',
     'condition': ('LIFETIME_STARS_GTE', 100)},
    {'key': 'STARS_500',       'title': 'Constellation',    'emoji': '🌟',
     'description': 'Earn 500 Stars in total.',
     'condition': ('LIFETIME_STARS_GTE', 500)},
    {'key': 'FIRST_GEM',       'title': 'First Gem',        'emoji': '💎',
     'description': 'Earn your very first Gem.',
     'condition': ('LIFETIME_GEMS_GTE', 1)},
    {'key': 'GEMS_25',         'title': 'Gem Hoarder',      'emoji': '💠',
     'description': 'Earn 25 Gems in total.',
     'condition': ('LIFETIME_GEMS_GTE', 25)},
    {'key': 'FIRST_STORY',     'title': 'Storyteller',      'emoji': '📖',
     'description': 'Finish your first story.',
     'condition': ('FIRST_ACTIVITY', 'STORY')},
    {'key': 'FIRST_DRAWING',   'title': 'Little Artist',    'emoji': '🎨',
     'description': 'Finish your first drawing.',
     'condition': ('FIRST_ACTIVITY', 'DRAWING')},
    {'key': 'FIRST_FITNESS',   'title': 'On the Move',      'emoji': '🏃',
     'description': 'Finish your first fitness session.',
     'condition': ('FIRST_ACTIVITY', 'FITNESS')},
    {'key': 'TRIATHLON',       'title': 'Triathlon',        'emoji': '🥇',
     'description': 'Finish all three activities in a single day.',
     'condition': ('TRIATHLON_DAYS_GTE', 1)},
    {'key': 'WEEK_WARRIOR',    'title': 'Week Warrior',     'emoji': '🔥',
     'description': 'Reach a 7-day Sync streak with your parent.',
     'condition': ('STREAK_GTE', ('SYNC_DAY', 7))},
    {'key': 'ADVENTURER',      'title': 'Adventurer',       'emoji': '🗺️',
     'description': 'Verify 5 co-adventures with your parent.',
     'condition': ('CO_ADVENTURES_VERIFIED_GTE', 5)},
    {'key': 'VAULT_VICTOR',    'title': 'Vault Victor',     'emoji': '🏆',
     'description': 'Complete a Family Vault.',
     'condition': ('VAULTS_COMPLETED_GTE', 1)},
]
ACHIEVEMENTS_BY_KEY = {a['key']: a for a in ACHIEVEMENTS}


def _condition_satisfied(pairing, cond) -> bool:
    """Pure evaluator — each condition type maps to a single DB query."""
    ctype, cval = cond
    if ctype == 'LIFETIME_STARS_GTE':
        return child_score(pairing.pairing_id)['stars'] >= int(cval)
    if ctype == 'LIFETIME_GEMS_GTE':
        return child_score(pairing.pairing_id)['gems'] >= int(cval)
    if ctype == 'FIRST_ACTIVITY':
        return TaskCompletion.objects.filter(
            pairing=pairing, activity_type=cval,
        ).exists()
    if ctype == 'TRIATHLON_DAYS_GTE':
        # Count distinct days the kid completed all three activity types.
        from django.db.models.functions import TruncDate
        rows = (
            TaskCompletion.objects
            .filter(pairing=pairing, activity_type__in=['STORY', 'DRAWING', 'FITNESS'])
            .annotate(day=TruncDate('created_at'))
            .values_list('day', 'activity_type')
        )
        by_day = {}
        for day, atype in rows:
            by_day.setdefault(day, set()).add(atype)
        triathlon_days = sum(1 for s in by_day.values() if len(s) == 3)
        return triathlon_days >= int(cval)
    if ctype == 'STREAK_GTE':
        stype, threshold = cval
        s = FamilyStreak.objects.filter(pairing=pairing, streak_type=stype).first()
        return bool(s and s.current_count >= int(threshold))
    if ctype == 'CO_ADVENTURES_VERIFIED_GTE':
        return CoAdventure.objects.filter(
            pairing=pairing, status=CoAdventureStatus.VERIFIED,
        ).count() >= int(cval)
    if ctype == 'VAULTS_COMPLETED_GTE':
        return FamilyVault.objects.filter(
            pairing=pairing,
            status__in=[VaultStatus.COMPLETE, VaultStatus.EXPIRED],
        ).filter(completed_at__isnull=False).count() >= int(cval)
    return False


def evaluate_achievements(pairing) -> list:
    """Unlock any newly-satisfied achievements. Returns the list of keys
    unlocked in this call (empty if nothing changed). Idempotent."""
    if pairing is None:
        return []
    already_unlocked = set(
        ChildAchievement.objects
        .filter(pairing=pairing)
        .values_list('achievement_key', flat=True)
    )
    newly = []
    for a in ACHIEVEMENTS:
        if a['key'] in already_unlocked:
            continue
        if _condition_satisfied(pairing, a['condition']):
            ChildAchievement.objects.create(
                pairing=pairing, achievement_key=a['key'],
            )
            newly.append(a['key'])
    return newly


def list_achievements_for_pairing(pairing_id: str) -> list:
    """Full catalog with per-child locked/unlocked state for the trophy room."""
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    unlocked = {}
    if pairing:
        unlocked = dict(
            ChildAchievement.objects
            .filter(pairing=pairing)
            .values_list('achievement_key', 'unlocked_at')
        )
    out = []
    for a in ACHIEVEMENTS:
        u = unlocked.get(a['key'])
        out.append({
            'key': a['key'],
            'title': a['title'],
            'emoji': a['emoji'],
            'description': a['description'],
            'unlocked': u is not None,
            'unlocked_at': u.isoformat() if u else None,
        })
    return out


# ---------------------------------------------------------------------------
# Daily quests (Tier 2 / Phase I) — visible "today's missions" panel on the
# child UI. Catalog is in code (no migration for new quests); 3 quests are
# picked deterministically per (child_id, date) so the kid sees the same set
# all day, and progress is recomputed from existing DB on every reward event
# (no per-event wiring needed).
# ---------------------------------------------------------------------------

QUEST_CATALOG = [
    {
        'key': 'READ_A_STORY', 'title': 'Story Time', 'emoji': '📖',
        'description': 'Finish one story today.',
        'kind': 'activity_count', 'activity_type': 'STORY', 'target': 1,
        'reward_stars': 5, 'reward_gems': 0,
    },
    {
        'key': 'DRAW_SOMETHING', 'title': 'Little Artist', 'emoji': '🎨',
        'description': 'Make one drawing today.',
        'kind': 'activity_count', 'activity_type': 'DRAWING', 'target': 1,
        'reward_stars': 5, 'reward_gems': 0,
    },
    {
        'key': 'STAY_ACTIVE', 'title': 'On the Move', 'emoji': '🏃',
        'description': 'Do one fitness session today.',
        'kind': 'activity_count', 'activity_type': 'FITNESS', 'target': 1,
        'reward_stars': 5, 'reward_gems': 0,
    },
    {
        'key': 'DOUBLE_TROUBLE', 'title': 'Double Trouble', 'emoji': '✌️',
        'description': 'Do any two activities today.',
        'kind': 'activity_total', 'target': 2,
        'reward_stars': 8, 'reward_gems': 0,
    },
    {
        'key': 'TRIATHLON_DAY', 'title': 'Triathlon Day', 'emoji': '🥇',
        'description': 'Finish all three activities today.',
        'kind': 'triathlon', 'target': 3,
        'reward_stars': 10, 'reward_gems': 1,
    },
    {
        'key': 'ADVENTURE_TIME', 'title': 'Adventure Time', 'emoji': '🗺️',
        'description': 'Finish a co-adventure with your parent today.',
        'kind': 'adventure_verified', 'target': 1,
        'reward_stars': 8, 'reward_gems': 0,
    },
]
QUEST_BY_KEY = {q['key']: q for q in QUEST_CATALOG}
QUESTS_PER_DAY = 3


def _today_keys_for_child(child_id: str, today) -> list:
    """Deterministic per-(child, date) selection of QUESTS_PER_DAY keys.

    Uses a hash seed so the kid sees the same 3 quests all day no matter
    when they refresh. Changing the date changes the set; changing the
    child_id changes the set (siblings get different quests on the same day).
    """
    seed_bytes = _hashlib.md5(f'{child_id}|{today.isoformat()}'.encode()).digest()
    rng = _random.Random(int.from_bytes(seed_bytes[:8], 'big'))
    pool = [q['key'] for q in QUEST_CATALOG]
    rng.shuffle(pool)
    return pool[:QUESTS_PER_DAY]


def _generate_todays_quests(pairing, today=None) -> list:
    """Create ChildDailyQuest rows for today if absent. Idempotent."""
    today = today or timezone.now().date()
    desired_keys = _today_keys_for_child(pairing.child_id, today)
    existing = set(
        ChildDailyQuest.objects
        .filter(pairing=pairing, quest_date=today)
        .values_list('quest_key', flat=True)
    )
    for key in desired_keys:
        if key in existing:
            continue
        cat = QUEST_BY_KEY[key]
        ChildDailyQuest.objects.create(
            pairing=pairing, quest_key=key, quest_date=today,
            target=cat['target'],
            reward_stars=cat['reward_stars'], reward_gems=cat['reward_gems'],
        )
    return list(
        ChildDailyQuest.objects
        .filter(pairing=pairing, quest_date=today)
        .order_by('quest_key')
    )


def _quest_progress(pairing, quest_key: str, today) -> int:
    """Current progress for a quest, recomputed from DB."""
    cat = QUEST_BY_KEY.get(quest_key)
    if not cat:
        return 0
    if cat['kind'] == 'activity_count':
        return TaskCompletion.objects.filter(
            pairing=pairing,
            activity_type=cat['activity_type'],
            created_at__date=today,
        ).count()
    if cat['kind'] == 'activity_total':
        return TaskCompletion.objects.filter(
            pairing=pairing,
            activity_type__in=['STORY', 'DRAWING', 'FITNESS'],
            created_at__date=today,
        ).count()
    if cat['kind'] == 'triathlon':
        return TaskCompletion.objects.filter(
            pairing=pairing,
            activity_type__in=['STORY', 'DRAWING', 'FITNESS'],
            created_at__date=today,
        ).values('activity_type').distinct().count()
    if cat['kind'] == 'adventure_verified':
        return CoAdventure.objects.filter(
            pairing=pairing,
            status=CoAdventureStatus.VERIFIED,
            parent_verified_at__date=today,
        ).count()
    return 0


def refresh_quest_progress(pairing, today=None) -> list:
    """Re-evaluate every active quest for today: grant reward + mark complete
    on any newly-finished quest. Idempotent — safe to call after every reward
    event. Returns the list of quest_keys completed during this call."""
    if pairing is None:
        return []
    today = today or timezone.now().date()
    quests = _generate_todays_quests(pairing, today)
    newly_completed = []
    for q in quests:
        if q.completed_at:
            continue
        progress = _quest_progress(pairing, q.quest_key, today)
        if progress < q.target:
            continue
        # Mark complete + grant reward atomically.
        with transaction.atomic():
            q.completed_at = timezone.now()
            if q.reward_stars:
                grant_currency(
                    pairing, Currency.STARS, q.reward_stars,
                    source=LedgerSource.DAILY_ACTIVITY, source_id=q.id,
                    metadata={'quest_key': q.quest_key, 'kind': 'daily_quest_reward'},
                )
            if q.reward_gems:
                grant_currency(
                    pairing, Currency.GEMS, q.reward_gems,
                    source=LedgerSource.DAILY_ACTIVITY, source_id=q.id,
                    metadata={'quest_key': q.quest_key, 'kind': 'daily_quest_reward'},
                )
            q.reward_granted_at = timezone.now()
            q.save(update_fields=['completed_at', 'reward_granted_at'])
        newly_completed.append(q.quest_key)
    return newly_completed


def list_todays_quests(pairing_id: str) -> dict:
    """API shape: catalog metadata + per-child state for today."""
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        return {'date': str(timezone.now().date()), 'quests': []}
    today = timezone.now().date()
    quests = _generate_todays_quests(pairing, today)
    out = []
    for q in quests:
        cat = QUEST_BY_KEY.get(q.quest_key, {})
        progress = _quest_progress(pairing, q.quest_key, today)
        out.append({
            'key': q.quest_key,
            'title': cat.get('title', q.quest_key),
            'emoji': cat.get('emoji', '⭐'),
            'description': cat.get('description', ''),
            'progress': min(progress, q.target),
            'target': q.target,
            'completed': q.completed_at is not None,
            'reward_stars': q.reward_stars,
            'reward_gems': q.reward_gems,
        })
    return {'date': str(today), 'quests': out}


# ---------------------------------------------------------------------------
# Custom tasks (Tier 3 / Phase M) — parent-defined off-platform tasks the
# kid claims for Stars. Frequency policed server-side: a DAILY task can be
# claimed once per UTC day, WEEKLY once per Monday-anchored week, ONE_TIME
# once ever (the task auto-deactivates on first successful claim).
# ---------------------------------------------------------------------------

def create_custom_task(
    pairing_id: str, name: str,
    reward_stars: int = 5, reward_gems: int = 0,
    frequency: str = CustomTaskFrequency.DAILY,
    description: str = '', emoji: str = '✅',
) -> CustomTask:
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        raise ValidationError('Unknown pairing.')
    if not name or not name.strip():
        raise ValidationError('Task name required.')
    return CustomTask.objects.create(
        pairing=pairing,
        name=name.strip()[:80],
        description=description or '',
        emoji=(emoji or '✅')[:8],
        reward_stars=max(0, int(reward_stars)),
        reward_gems=max(0, int(reward_gems)),
        frequency=frequency if frequency in CustomTaskFrequency.values
                            else CustomTaskFrequency.DAILY,
    )


def _claim_window_start(frequency: str, now=None):
    """Earliest claim timestamp that still counts the kid as 'already claimed
    this period'. Used to enforce the per-frequency cooldown."""
    now = now or timezone.now()
    if frequency == CustomTaskFrequency.DAILY:
        # Start of UTC day.
        return now.replace(hour=0, minute=0, second=0, microsecond=0)
    if frequency == CustomTaskFrequency.WEEKLY:
        return _week_start(now)
    # ONE_TIME — any prior claim blocks all future claims.
    return None


def claim_custom_task(task_id: str) -> CustomTaskClaim:
    """Kid claims a task; grants Stars/Gems via the ledger; enforces
    frequency cooldown; auto-deactivates ONE_TIME tasks after success."""
    with transaction.atomic():
        task = CustomTask.objects.select_for_update().get(id=task_id)
        if not task.active:
            raise ValidationError('Task is not active.')

        window_start = _claim_window_start(task.frequency)
        last_claim_q = task.claims.order_by('-claimed_at')
        if window_start is None:
            # ONE_TIME — any prior claim is disqualifying.
            if last_claim_q.exists():
                raise ValidationError('One-time task already claimed.')
        else:
            recent = last_claim_q.filter(claimed_at__gte=window_start).first()
            if recent:
                raise ValidationError(
                    f'Already claimed this {task.frequency.lower()} period.'
                )

        # Grant via the ledger (cap-aware, idempotent if a key is supplied).
        actual_stars = grant_currency(
            task.pairing, Currency.STARS, task.reward_stars,
            source=LedgerSource.DAILY_ACTIVITY, source_id=task.id,
            metadata={'custom_task_name': task.name, 'kind': 'custom_task'},
        ) if task.reward_stars else 0
        actual_gems = grant_currency(
            task.pairing, Currency.GEMS, task.reward_gems,
            source=LedgerSource.DAILY_ACTIVITY, source_id=task.id,
            metadata={'custom_task_name': task.name, 'kind': 'custom_task'},
        ) if task.reward_gems else 0

        claim = CustomTaskClaim.objects.create(
            task=task,
            stars_awarded=actual_stars,
            gems_awarded=actual_gems,
        )

        if task.frequency == CustomTaskFrequency.ONE_TIME:
            task.active = False
            task.save(update_fields=['active'])
    return claim


def list_custom_tasks(pairing_id: str, include_inactive: bool = False) -> list:
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        return []
    qs = CustomTask.objects.filter(pairing=pairing)
    if not include_inactive:
        qs = qs.filter(active=True)
    out = []
    for t in qs.order_by('-created_at'):
        window_start = _claim_window_start(t.frequency)
        if window_start is None:
            can_claim_now = t.active and not t.claims.exists()
        else:
            can_claim_now = t.active and not t.claims.filter(
                claimed_at__gte=window_start,
            ).exists()
        out.append({
            'id': str(t.id),
            'name': t.name,
            'description': t.description,
            'emoji': t.emoji,
            'reward_stars': t.reward_stars,
            'reward_gems': t.reward_gems,
            'frequency': t.frequency,
            'active': t.active,
            'can_claim_now': can_claim_now,
        })
    return out


def deactivate_custom_task(task_id: str) -> CustomTask:
    task = CustomTask.objects.get(id=task_id)
    task.active = False
    task.save(update_fields=['active'])
    return task


# ---------------------------------------------------------------------------
# Weekly family summary (Tier 3 / Phase N) — aggregates the family's week
# for the parent dashboard (and the optional Sunday-evening recap email).
# Pure aggregation; no schema change. `week_of` defaults to the current week.
# ---------------------------------------------------------------------------

def weekly_family_summary(pairing_id: str, week_of=None) -> dict:
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        return {'pairing_id': pairing_id, 'week_start': None, 'data': None}

    week_start = _week_start(week_of) if week_of else _week_start()
    week_end = week_start + timedelta(days=7)

    # Currency flows (signed sums on the ledger).
    ledger_rows = (
        CurrencyLedger.objects
        .filter(pairing=pairing, created_at__gte=week_start, created_at__lt=week_end)
        .values('currency')
        .annotate(
            earned=Sum('delta', filter=Q(delta__gt=0)),
            spent=Sum('delta', filter=Q(delta__lt=0)),
        )
    )
    flows = {r['currency']: r for r in ledger_rows}
    stars_earned = int(flows.get(Currency.STARS, {}).get('earned') or 0)
    stars_spent = -int(flows.get(Currency.STARS, {}).get('spent') or 0)
    gems_earned = int(flows.get(Currency.GEMS, {}).get('earned') or 0)
    bond_tokens_earned = int(flows.get(Currency.BOND_TOKENS, {}).get('earned') or 0)

    # Activities — flat count + per-type breakdown.
    from django.db.models import Count
    activity_breakdown = dict(
        TaskCompletion.objects
        .filter(pairing=pairing, created_at__gte=week_start, created_at__lt=week_end)
        .values_list('activity_type')
        .annotate(n=Count('id'))
        .values_list('activity_type', 'n')
    )
    activities_completed = sum(activity_breakdown.values())

    # Kudos sent (either direction).
    kudos_count = Kudos.objects.filter(
        pairing=pairing, sent_at__gte=week_start, sent_at__lt=week_end,
    ).count()

    # Co-adventures verified this week.
    co_adv_verified = CoAdventure.objects.filter(
        pairing=pairing, status=CoAdventureStatus.VERIFIED,
        parent_verified_at__gte=week_start, parent_verified_at__lt=week_end,
    ).count()

    # Vaults completed this week.
    vaults_completed = FamilyVault.objects.filter(
        pairing=pairing,
        completed_at__gte=week_start, completed_at__lt=week_end,
    ).count()

    # New badges unlocked this week.
    new_achievements = ChildAchievement.objects.filter(
        pairing=pairing,
        unlocked_at__gte=week_start, unlocked_at__lt=week_end,
    ).count()

    # Quests completed this week.
    quests_completed = ChildDailyQuest.objects.filter(
        pairing=pairing,
        completed_at__gte=week_start, completed_at__lt=week_end,
    ).count()

    # Best current streak.
    best = FamilyStreak.objects.filter(pairing=pairing).order_by('-current_count').first()
    best_streak = (
        {'type': best.streak_type, 'count': best.current_count}
        if best else None
    )

    active_vault = FamilyVault.objects.filter(
        pairing=pairing, status=VaultStatus.ACTIVE,
    ).first()
    vault_snapshot = None
    if active_vault:
        vault_snapshot = {
            'description': active_vault.description,
            'current': active_vault.current_bond_tokens,
            'target': active_vault.target_bond_tokens,
            'progress_pct': active_vault.progress_pct,
        }

    return {
        'pairing_id': pairing_id,
        'week_start': week_start.date().isoformat(),
        'week_end_exclusive': week_end.date().isoformat(),
        'currency': {
            'stars_earned': stars_earned,
            'stars_spent': stars_spent,
            'gems_earned': gems_earned,
            'bond_tokens_earned': bond_tokens_earned,
        },
        'activities': {
            'total': activities_completed,
            'by_type': activity_breakdown,
        },
        'engagement': {
            'kudos_sent': kudos_count,
            'co_adventures_verified': co_adv_verified,
            'vaults_completed': vaults_completed,
            'achievements_unlocked': new_achievements,
            'quests_completed': quests_completed,
        },
        'best_streak': best_streak,
        'active_vault': vault_snapshot,
    }


def consume_active_boost(pairing) -> float:
    """Apply and consume the most recent unconsumed surprise-gift boost.

    Surprise gifts can carry a `boost_multiplier` (up to 1.5x). The first
    star-earning event after such a gift gets the boost; the gift is then
    marked consumed so the boost only fires once.

    Returns the multiplier (1.0 when no boost is active). Caller multiplies
    a Star amount by this value before calling grant_currency.
    """
    if pairing is None:
        return 1.0
    cutoff = timezone.now() - timedelta(days=7)  # safety window — older gifts expire silently
    with transaction.atomic():
        gift = (
            SurpriseGift.objects
            .select_for_update()
            .filter(
                pairing=pairing,
                boost_multiplier__isnull=False,
                boost_consumed_at__isnull=True,
                created_at__gte=cutoff,
            )
            .order_by('-created_at')
            .first()
        )
        if not gift or not gift.boost_multiplier:
            return 1.0
        gift.boost_consumed_at = timezone.now()
        gift.save(update_fields=['boost_consumed_at'])
        return float(gift.boost_multiplier)


def refund_currency(pairing, currency, amount, source, source_id='', metadata=None):
    """Issue a positive ledger entry to refund a prior spend.

    Refunds are uncapped by design — they restore previously-earned value,
    they don't grant new value, so weekly caps don't apply.
    """
    if amount <= 0 or pairing is None:
        return 0
    CurrencyLedger.objects.create(
        pairing=pairing,
        currency=currency,
        delta=amount,
        source=source,
        source_id=str(source_id) if source_id else '',
        metadata=metadata or {},
    )
    return amount


# Spec-defined token grants per streak event
TOKEN_GRANT = {
    StreakType.SYNC_DAY: 2,
    StreakType.KINDNESS_ACT: 1,   # capped 3/day
    StreakType.CO_ADVENTURE_WIN: 5,
}

# ---------------------------------------------------------------------------
# Pairing initialisation — called from core-service on pairing creation.
# ---------------------------------------------------------------------------

def initialise_pairing(
    pairing_id: str,
    parent_id: str,
    child_id: str,
    age_group: str = 'JUNIOR',
) -> Pairing:
    """Initialise all bonding records for a new pairing. Idempotent."""
    print(f"[DEBUG] initialise_pairing called: pairing_id={pairing_id}, parent_id={parent_id}, child_id={child_id}")
    with transaction.atomic():
        pairing, created = Pairing.objects.get_or_create(
            pairing_id=pairing_id,
            defaults={
                'parent_id': parent_id,
                'child_id': child_id,
                'age_group': age_group,
                'bonding_enabled': True,  # Set to True for testing
            },
        )
        print(f"[DEBUG] Pairing created={created}, bonding_enabled={pairing.bonding_enabled}")
        # Always (re)ensure the side-records exist; create_or_get keeps it safe.
        NotificationPolicy.objects.get_or_create(pairing=pairing)
        for stype in (StreakType.SYNC_DAY, StreakType.KINDNESS_ACT, StreakType.CO_ADVENTURE_WIN):
            FamilyStreak.objects.get_or_create(pairing=pairing, streak_type=stype)
        if created:
            # Blank vault — parent will set a real target during onboarding.
            FamilyVault.objects.create(
                pairing=pairing,
                description='',
                target_bond_tokens=50,
                real_world_reward='',
                status=VaultStatus.ACTIVE,
            )
    return pairing


# ---------------------------------------------------------------------------
# Daily activity rewards (reading / drawing / fitness)
# ---------------------------------------------------------------------------

# Map the various client labels onto the canonical TaskCompletion activity_type.
ACTIVITY_ALIASES = {
    'READING': 'STORY', 'STORY': 'STORY',
    'DRAWING': 'DRAWING', 'DRAW': 'DRAWING',
    'FITNESS': 'FITNESS', 'SPORT': 'FITNESS',
}
# Marker so daily-activity completions are distinguishable from any other
# TaskCompletion (e.g. engagement-scoring write-throughs).
DAILY_ACTIVITY_MARKER = 'DAILY_ACTIVITY'
DAILY_FIRST_TIME_STARS = 20        # first completion of an activity, per day
ALL_THREE_BONUS_GEMS = 1           # finishing all three (first time) that day
THREE_ACTIVITIES = {'STORY', 'DRAWING', 'FITNESS'}


def bump_repeat_counter(child_id: str, activity_type: str) -> int:
    """Increment the kid's repeat-counter for this activity. Returns new count."""
    counter, _ = RepeatActivityCounter.objects.get_or_create(
        child_id=child_id, activity_type=activity_type,
    )
    counter.count = (counter.count or 0) + 1
    counter.save(update_fields=['count', 'last_updated_at'])
    return counter.count


def repeats_to_next_gem(child_id: str, activity_type: str) -> int:
    """How many more repeats until the next guaranteed gem (1..PITY_GEM_THRESHOLD)."""
    counter = RepeatActivityCounter.objects.filter(
        child_id=child_id, activity_type=activity_type,
    ).first()
    cur = counter.count if counter else 0
    rem = cur % PITY_GEM_THRESHOLD
    return PITY_GEM_THRESHOLD - rem if rem > 0 else PITY_GEM_THRESHOLD


def record_activity_completion(pairing_id: str, child_id: str, activity_type: str) -> dict:
    """Reward a child for finishing a main activity (reading/drawing/fitness).

    Rules (all currency events go through the ledger so the weekly cap fires
    automatically — see grant_currency):
      * First completion of an activity that day  -> +20 Stars.
      * Finishing all three (first time) that day -> +1 bonus Gem.
      * Every completion after the first of its kind that day -> 0 Stars, but a
        slight (15%) chance of a Gem.

    Returned `stars_awarded` / `gems_awarded` reflect what the ledger
    actually granted, which may be 0 once the weekly cap has been hit.
    """
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    atype = ACTIVITY_ALIASES.get((activity_type or '').upper(), 'OTHER')
    today = timezone.now().date()

    # Only daily-activity completions for this child, today.
    todays = TaskCompletion.objects.filter(
        child_id=child_id,
        task_definition_id=DAILY_ACTIVITY_MARKER,
        created_at__date=today,
    )
    first_time = not todays.filter(activity_type=atype).exists()

    base_stars = DAILY_FIRST_TIME_STARS if first_time else 0
    # Pity-counter mechanic (Tier 2): every Nth repeat of an activity
    # guarantees a gem instead of relying on a 15% random drop. Gives the
    # kid visible progress ("3 more drawings until next gem") and removes
    # the slot-machine feel.
    if first_time:
        requested_gems = 0
    else:
        new_count = bump_repeat_counter(child_id, atype)
        requested_gems = 1 if new_count % PITY_GEM_THRESHOLD == 0 else 0
    # Surprise-gift boost (parent's "you got this!" reward) applies to the
    # very next star grant and then expires. Returns 1.0 when no boost.
    boost = consume_active_boost(pairing) if base_stars > 0 else 1.0
    requested_stars = int(round(base_stars * boost))

    completion = TaskCompletion.objects.create(
        pairing=pairing,
        child_id=child_id,
        activity_type=atype,
        task_definition_id=DAILY_ACTIVITY_MARKER,
        engagement_score=0,
        engagement_signals_json={},
        stars_awarded=0,  # set below from the ledger's actual grant
        gems_awarded=0,
    )

    # Route the grants through the ledger (cap-aware).
    actual_stars = grant_currency(
        pairing, Currency.STARS, requested_stars,
        source=LedgerSource.DAILY_ACTIVITY, source_id=completion.id,
        metadata={'activity_type': atype, 'first_time_today': first_time},
    )
    actual_gems = grant_currency(
        pairing, Currency.GEMS, requested_gems,
        source=LedgerSource.DAILY_ACTIVITY, source_id=completion.id,
        metadata={'activity_type': atype, 'first_time_today': first_time},
    )

    all_three_bonus = False
    if first_time:
        # Distinct first-time activities finished today (TaskCompletion is the
        # source of truth for "did they do the activity"; the ledger is the
        # source of truth for "how much currency"). Even a capped grant counts
        # toward the triad — the kid still finished the activity.
        first_time_types = set(
            todays.filter(activity_type__in=THREE_ACTIVITIES)
            .values_list('activity_type', flat=True)
        )
        first_time_types.add(atype)  # this new completion isn't in `todays` yet
        if THREE_ACTIVITIES.issubset(first_time_types):
            bonus = grant_currency(
                pairing, Currency.GEMS, ALL_THREE_BONUS_GEMS,
                source=LedgerSource.DAILY_ACTIVITY, source_id=completion.id,
                metadata={'all_three_bonus': True},
            )
            actual_gems += bonus
            all_three_bonus = bonus > 0  # bonus may be 0 if cap reached

    completion.stars_awarded = actual_stars
    completion.gems_awarded = actual_gems
    completion.save(update_fields=['stars_awarded', 'gems_awarded'])

    # Re-check FIRST_ACTIVITY + TRIATHLON badges (grant_currency already fired
    # for any star/gem grants, but a 0-star repeat could still complete the
    # triathlon, and we need an explicit pass for that).
    try:
        evaluate_achievements(pairing)
    except Exception:
        pass
    # Re-evaluate today's quests so a newly-finished one grants its reward
    # within the same response.
    try:
        refresh_quest_progress(pairing)
    except Exception:
        pass

    return {
        'activity_type': atype,
        'first_time_today': first_time,
        'stars_awarded': actual_stars,
        'gems_awarded': actual_gems,
        'all_three_bonus': all_three_bonus,
    }


def child_score(pairing_id: str) -> dict:
    """Lifetime Stars/Gems earned (positive ledger deltas only).

    "Earned" here means everything that hit the ledger as a grant — including
    grants later spent. The Shop wallet (`child_wallet`) is earned minus spent.
    """
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        return {'stars': 0, 'gems': 0}
    agg = (
        CurrencyLedger.objects
        .filter(pairing=pairing, delta__gt=0)
        .values('currency')
        .annotate(s=Sum('delta'))
    )
    earned = {row['currency']: row['s'] or 0 for row in agg}
    return {
        'stars': int(earned.get(Currency.STARS, 0)),
        'gems': int(earned.get(Currency.GEMS, 0)),
    }


# ---------------------------------------------------------------------------
# Shop — spending Stars/Gems
# ---------------------------------------------------------------------------

STARS_PER_HOUR = 200          # 1h of app time = 200 Stars (pro-rata by minute)
GEM_TO_STARS = 1000           # 1 Gem = 1000 Stars when paying for a prize


def time_cost_stars(minutes: int) -> int:
    """Stars required for `minutes` of app time (200 / hour, pro-rata)."""
    minutes = max(1, int(minutes))
    return int(round(minutes * STARS_PER_HOUR / 60))


def child_wallet(pairing_id: str) -> dict:
    """Spendable Stars/Gems = SUM(ledger.delta) per currency.

    Earned/spent fields are derived from the same ledger so they always agree
    with the headline balance (no more dual-aggregation drift).
    """
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        return {
            'stars': 0, 'gems': 0,
            'earned_stars': 0, 'earned_gems': 0,
            'spent_stars': 0, 'spent_gems': 0,
        }
    rows = (
        CurrencyLedger.objects
        .filter(pairing=pairing, currency__in=[Currency.STARS, Currency.GEMS])
        .values('currency')
        .annotate(
            balance=Sum('delta'),
            earned=Sum('delta', filter=Q(delta__gt=0)),
            spent=Sum('delta', filter=Q(delta__lt=0)),
        )
    )
    by_currency = {r['currency']: r for r in rows}
    s = by_currency.get(Currency.STARS, {})
    g = by_currency.get(Currency.GEMS, {})
    spent_stars = -int(s.get('spent') or 0)  # spent is stored negative
    spent_gems = -int(g.get('spent') or 0)
    return {
        'stars': max(0, int(s.get('balance') or 0)),
        'gems': max(0, int(g.get('balance') or 0)),
        'earned_stars': int(s.get('earned') or 0),
        'earned_gems': int(g.get('earned') or 0),
        'spent_stars': spent_stars,
        'spent_gems': spent_gems,
    }


# ── Time purchases (Stars -> temporary access to a blocked app) ─────────────

def resolve_time_pass_mode(pairing, package_name: str) -> str:
    """Pick the approval mode for this (pairing, package) — package-specific
    override > pairing-wide default > module-level DEFAULT_TIME_PASS_MODE."""
    pkg_row = TimePassPolicy.objects.filter(
        pairing=pairing, package_name=package_name,
    ).first()
    if pkg_row:
        return pkg_row.mode
    default_row = TimePassPolicy.objects.filter(
        pairing=pairing, package_name='',
    ).first()
    if default_row:
        return default_row.mode
    return DEFAULT_TIME_PASS_MODE


def request_time_purchase(pairing_id, device_id, package_name, app_name, minutes) -> TimePurchase:
    """Charge Stars for time on a blocked app.

    Honors TimePassPolicy:
      * AUTO mode → create as APPROVED immediately + set expires_at; the
        child sees instant unlock and the native agent picks it up on its
        next 30 s poll.
      * ASK  mode → create as REQUESTED; the parent must approve.
    """
    from start_app.models import Device  # local import to avoid app-load cycles
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        raise ValidationError('Unknown pairing.')
    device = Device.objects.filter(device_id=device_id).first()
    if not device:
        raise ValidationError('Unknown device.')
    minutes = max(1, int(minutes))
    cost = time_cost_stars(minutes)
    mode = resolve_time_pass_mode(pairing, package_name)

    with transaction.atomic():
        is_auto = mode == TimePassMode.AUTO
        now = timezone.now()
        tp = TimePurchase.objects.create(
            pairing=pairing, device=device,
            package_name=package_name, app_name=app_name or package_name,
            minutes=minutes, stars_cost=cost,
            status=TimePurchaseStatus.APPROVED if is_auto else TimePurchaseStatus.REQUESTED,
            approved_at=now if is_auto else None,
            expires_at=(now + timedelta(minutes=minutes)) if is_auto else None,
        )
        # Will raise ValidationError if insufficient — atomic block rolls back
        # the TimePurchase create, so no orphaned row.
        spend_currency(
            pairing, Currency.STARS, cost,
            source=LedgerSource.TIME_PASS_SPEND, source_id=tp.id,
            metadata={'package': package_name, 'minutes': minutes, 'auto_approved': is_auto},
        )
    return tp


# ── TimePassPolicy CRUD (parent-side per-app overrides) ─────────────────────

def list_time_pass_policies(pairing_id: str) -> list:
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        return []
    rows = TimePassPolicy.objects.filter(pairing=pairing).order_by(
        'package_name',
    )
    return [
        {
            'id': str(r.id),
            'package_name': r.package_name,
            'mode': r.mode,
            'is_default': r.package_name == '',
            'updated_at': r.updated_at.isoformat(),
        }
        for r in rows
    ]


def upsert_time_pass_policy(pairing_id: str, package_name: str, mode: str) -> dict:
    """Set the mode for a given (pairing, package). Empty package_name sets
    the pairing-wide default. Returns the saved row as a dict."""
    if mode not in TimePassMode.values:
        raise ValidationError(f'Invalid mode: {mode}')
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        raise ValidationError('Unknown pairing.')
    row, _ = TimePassPolicy.objects.update_or_create(
        pairing=pairing, package_name=package_name or '',
        defaults={'mode': mode},
    )
    return {
        'id': str(row.id),
        'package_name': row.package_name,
        'mode': row.mode,
        'is_default': row.package_name == '',
        'updated_at': row.updated_at.isoformat(),
    }


def delete_time_pass_policy(policy_id: str) -> None:
    TimePassPolicy.objects.filter(id=policy_id).delete()


def approve_time_purchase(purchase_id) -> TimePurchase:
    with transaction.atomic():
        tp = TimePurchase.objects.select_for_update().get(id=purchase_id)
        if tp.status != TimePurchaseStatus.REQUESTED:
            return tp
        now = timezone.now()
        tp.status = TimePurchaseStatus.APPROVED
        tp.approved_at = now
        tp.expires_at = now + timedelta(minutes=tp.minutes)
        tp.save(update_fields=['status', 'approved_at', 'expires_at'])
    return tp


def deny_time_purchase(purchase_id) -> TimePurchase:
    """Parent denies → refund Stars via a positive ledger entry."""
    with transaction.atomic():
        tp = TimePurchase.objects.select_for_update().get(id=purchase_id)
        if tp.status == TimePurchaseStatus.REQUESTED:
            tp.status = TimePurchaseStatus.DENIED
            tp.save(update_fields=['status'])
            refund_currency(
                tp.pairing, Currency.STARS, tp.stars_cost,
                source=LedgerSource.TIME_PASS_REFUND, source_id=tp.id,
                metadata={'package': tp.package_name},
            )
    return tp


def active_time_pass_packages(device) -> set:
    """Packages with a live, approved time pass for this device (suppress block)."""
    now = timezone.now()
    return set(
        TimePurchase.objects.filter(
            device=device, status=TimePurchaseStatus.APPROVED, expires_at__gt=now,
        ).values_list('package_name', flat=True)
    )


def active_time_passes_for_device(device_id: str) -> list:
    """Per-package list of live time passes the native agent can use to
    suppress limit + schedule enforcement.

    Returns: [{'package_name': 'com.x', 'expires_at': '2026-..', 'minutes': 60}, ...]
    """
    from start_app.models import Device
    device = Device.objects.filter(device_id=device_id).first()
    if not device:
        return []
    now = timezone.now()
    rows = TimePurchase.objects.filter(
        device=device, status=TimePurchaseStatus.APPROVED, expires_at__gt=now,
    ).values('package_name', 'expires_at', 'minutes')
    return [
        {
            'package_name': r['package_name'],
            'expires_at': r['expires_at'].isoformat(),
            'minutes': r['minutes'],
        }
        for r in rows
    ]


# ── Prizes (Gems / Stars -> real-life rewards the parent defines) ───────────

def create_prize(pairing_id, name, gem_cost, description='') -> Prize:
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        raise ValidationError('Unknown pairing.')
    return Prize.objects.create(
        pairing=pairing, name=name[:120],
        description=description or '', gem_cost=max(1, int(gem_cost)),
    )


def redeem_prize(pairing_id, prize_id, currency='GEMS') -> PrizeRedemption:
    """Child requests a prize, paying Gems or Stars. Atomic spend."""
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        raise ValidationError('Unknown pairing.')
    prize = Prize.objects.filter(id=prize_id, pairing=pairing, active=True).first()
    if not prize:
        raise ValidationError('Prize not found.')
    currency = (currency or 'GEMS').upper()
    stars_spent = prize.gem_cost * GEM_TO_STARS if currency == 'STARS' else 0
    gems_spent = prize.gem_cost if currency != 'STARS' else 0

    with transaction.atomic():
        red = PrizeRedemption.objects.create(
            pairing=pairing, prize=prize, prize_name=prize.name,
            gem_cost=prize.gem_cost,
            paid_currency='STARS' if currency == 'STARS' else 'GEMS',
            stars_spent=stars_spent, gems_spent=gems_spent,
            status=PrizeRedemptionStatus.REQUESTED,
        )
        if currency == 'STARS':
            spend_currency(
                pairing, Currency.STARS, stars_spent,
                source=LedgerSource.PRIZE_SPEND, source_id=red.id,
                metadata={'prize_name': prize.name},
            )
        else:
            spend_currency(
                pairing, Currency.GEMS, gems_spent,
                source=LedgerSource.PRIZE_SPEND, source_id=red.id,
                metadata={'prize_name': prize.name},
            )
    return red


def approve_redemption(redemption_id) -> PrizeRedemption:
    r = PrizeRedemption.objects.get(id=redemption_id)
    if r.status == PrizeRedemptionStatus.REQUESTED:
        r.status = PrizeRedemptionStatus.APPROVED
        r.approved_at = timezone.now()
        r.save(update_fields=['status', 'approved_at'])
    return r


def deny_redemption(redemption_id) -> PrizeRedemption:
    """Parent denies → refund the currency that was spent."""
    with transaction.atomic():
        r = PrizeRedemption.objects.select_for_update().get(id=redemption_id)
        if r.status in (PrizeRedemptionStatus.REQUESTED, PrizeRedemptionStatus.APPROVED):
            r.status = PrizeRedemptionStatus.DENIED
            r.save(update_fields=['status'])
            if r.stars_spent:
                refund_currency(
                    r.pairing, Currency.STARS, r.stars_spent,
                    source=LedgerSource.PRIZE_REFUND, source_id=r.id,
                    metadata={'prize_name': r.prize_name},
                )
            if r.gems_spent:
                refund_currency(
                    r.pairing, Currency.GEMS, r.gems_spent,
                    source=LedgerSource.PRIZE_REFUND, source_id=r.id,
                    metadata={'prize_name': r.prize_name},
                )
    return r


def mark_redemption_received(redemption_id) -> PrizeRedemption:
    r = PrizeRedemption.objects.get(id=redemption_id)
    if r.status == PrizeRedemptionStatus.APPROVED:
        r.status = PrizeRedemptionStatus.RECEIVED
        r.received_at = timezone.now()
        r.save(update_fields=['status', 'received_at'])
    return r


def bonding_config(pairing_id: str) -> dict:
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        return {
            'bondingEnabled': False, 'ageGroup': 'JUNIOR',
            'parentAvatarId': None, 'activeVaultId': None,
        }
    active_vault = FamilyVault.objects.filter(
        pairing=pairing, status=VaultStatus.ACTIVE,
    ).first()
    return {
        'bondingEnabled': pairing.bonding_enabled,
        'ageGroup': pairing.age_group,
        'parentAvatarId': str(pairing.parent_avatar_id) if pairing.parent_avatar_id else None,
        'activeVaultId': str(active_vault.id) if active_vault else None,
    }


# ---------------------------------------------------------------------------
# Family Vault
# ---------------------------------------------------------------------------

def create_vault(pairing_id: str, description: str, target: int, reward: str) -> FamilyVault:
    pairing = Pairing.objects.get(pairing_id=pairing_id)
    # If a previous vault is ACTIVE, pause it. Only one ACTIVE at a time.
    FamilyVault.objects.filter(pairing=pairing, status=VaultStatus.ACTIVE).update(
        status=VaultStatus.PAUSED,
    )
    return FamilyVault.objects.create(
        pairing=pairing,
        description=description,
        target_bond_tokens=max(1, int(target)),
        real_world_reward=reward,
        status=VaultStatus.ACTIVE,
    )


def grant_bond_tokens(pairing_id: str, amount: int, contributor_id: str, role: str) -> Optional[FamilyVault]:
    """Add BondTokens to the active vault + mirror the event in the ledger.

    BondTokens are uncapped (they fill the vault, no weekly limit), but a
    ledger row is written so the audit trail covers all currency types.
    """
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        return None
    vault = FamilyVault.objects.filter(pairing=pairing, status=VaultStatus.ACTIVE).first()
    if not vault:
        return None
    with transaction.atomic():
        vault.add_tokens(amount, contributor_id=contributor_id, contributor_role=role)
        grant_currency(
            pairing, Currency.BOND_TOKENS, amount,
            source=LedgerSource.VAULT_GRANT, source_id=vault.id,
            metadata={'contributor_id': contributor_id, 'role': role},
        )
    return vault


def configure_active_vault(pairing_id: str, description: str, target: int, reward: str) -> FamilyVault:
    """Set the reward/target/description on the pairing's active vault in place
    (preserving accumulated BondTokens). Creates one if none is active."""
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        raise ValidationError('Unknown pairing.')
    target = max(1, int(target))
    vault = FamilyVault.objects.filter(pairing=pairing, status=VaultStatus.ACTIVE).first()
    if not vault:
        return FamilyVault.objects.create(
            pairing=pairing, description=description or '',
            target_bond_tokens=target, real_world_reward=reward or '',
            status=VaultStatus.ACTIVE,
        )
    vault.description = description or ''
    vault.real_world_reward = reward or ''
    vault.target_bond_tokens = target
    # If the new target is at/under what's already collected, complete it now.
    if vault.current_bond_tokens >= target:
        vault.status = VaultStatus.COMPLETE
        if not vault.completed_at:
            vault.completed_at = timezone.now()
    vault.save(update_fields=[
        'description', 'real_world_reward', 'target_bond_tokens', 'status', 'completed_at',
    ])
    return vault


def confirm_vault_reward(vault_id: str) -> FamilyVault:
    """Parent claims a COMPLETE vault's reward. Marks confirmed.

    Previously this auto-opened a fresh vault with the SAME description so
    the cycle "continued" — but that's bad UX (same goal repeatedly). Tier 3
    fix: leave the no-active-vault state visible so the parent's dashboard
    can prompt "What's next?" and the parent picks a new reward via
    `vault_configure` or `vault_create`.
    """
    with transaction.atomic():
        vault = FamilyVault.objects.select_for_update().get(id=vault_id)
        if vault.status != VaultStatus.COMPLETE:
            raise ValidationError('Vault not yet complete.')
        vault.confirmed_at = timezone.now()
        vault.save(update_fields=['confirmed_at'])
        try:
            evaluate_achievements(vault.pairing)
        except Exception:
            pass
    return vault


# ---------------------------------------------------------------------------
# Co-Adventure
# ---------------------------------------------------------------------------

def create_co_adventure(
    pairing_id: str, title: str, description: str,
    reward_stars: int = 0, reward_gems: int = 0,
    age_group_required: Optional[str] = None,
) -> CoAdventure:
    pairing = Pairing.objects.get(pairing_id=pairing_id)
    return CoAdventure.objects.create(
        pairing=pairing, title=title, description=description,
        reward_stars=reward_stars, reward_gems=reward_gems,
        age_group_required=age_group_required,
    )


def child_complete_adventure(adventure_id: str) -> CoAdventure:
    adv = CoAdventure.objects.get(id=adventure_id)
    if adv.status not in (CoAdventureStatus.PENDING, CoAdventureStatus.CHILD_DONE):
        raise ValidationError(f'Adventure cannot transition from {adv.status}.')
    adv.child_completed_at = timezone.now()
    adv.status = CoAdventureStatus.CHILD_DONE
    adv.save(update_fields=['child_completed_at', 'status'])
    return adv


def parent_verify_adventure(adventure_id: str, reaction_clip_id: Optional[str] = None) -> CoAdventure:
    """Parent confirms — triggers Star/Gem reward + BondToken + streak event."""
    with transaction.atomic():
        adv = CoAdventure.objects.select_for_update().get(id=adventure_id)
        if adv.status != CoAdventureStatus.CHILD_DONE:
            raise ValidationError('Child has not yet marked their half done.')
        adv.status = CoAdventureStatus.VERIFIED
        adv.parent_verified_at = timezone.now()
        if reaction_clip_id:
            adv.parent_reaction_clip_id = reaction_clip_id
        adv.save()

        # Star / Gem rewards (cap-aware via the ledger).
        if adv.reward_stars:
            grant_currency(
                adv.pairing, Currency.STARS, int(adv.reward_stars),
                source=LedgerSource.CO_ADVENTURE, source_id=adv.id,
                metadata={'title': adv.title},
            )
        if adv.reward_gems:
            grant_currency(
                adv.pairing, Currency.GEMS, int(adv.reward_gems),
                source=LedgerSource.CO_ADVENTURE, source_id=adv.id,
                metadata={'title': adv.title},
            )

        # BondToken contribution + streak.
        grant_bond_tokens(
            adv.pairing.pairing_id,
            TOKEN_GRANT[StreakType.CO_ADVENTURE_WIN],
            contributor_id=adv.pairing.parent_id, role=Role.PARENT,
        )
        _bump_streak(adv.pairing, StreakType.CO_ADVENTURE_WIN)
        try:
            evaluate_achievements(adv.pairing)
        except Exception:
            pass
        try:
            refresh_quest_progress(adv.pairing)
        except Exception:
            pass
    return adv


# ---------------------------------------------------------------------------
# Kudos
# ---------------------------------------------------------------------------

def send_kudos(
    pairing_id: str, sender_id: str, sender_role: str, recipient_id: str,
    kudos_type: str, media_url: Optional[str] = None, preset_key: Optional[str] = None,
    message: Optional[str] = None,
) -> Kudos:
    pairing = Pairing.objects.get(pairing_id=pairing_id)
    # Voice notes start PENDING and trigger async safety scan.
    safety = SafetyStatus.PENDING if kudos_type == KudosType.VOICE_NOTE else SafetyStatus.APPROVED
    kudos = Kudos.objects.create(
        pairing=pairing,
        sender_id=sender_id, sender_role=sender_role,
        recipient_id=recipient_id,
        type=kudos_type,
        media_url=media_url, preset_key=preset_key, message=message,
        safety_status=safety,
    )
    if kudos_type == KudosType.VOICE_NOTE and media_url:
        VoiceClip.objects.create(
            owner_id=sender_id, owner_role=sender_role,
            audio_url=media_url, safety_status=SafetyStatus.PENDING,
        )
    _maybe_kindness_event(pairing)
    return kudos


def mark_kudos_seen(kudos_id: str) -> Kudos:
    kudos = Kudos.objects.get(id=kudos_id)
    if kudos.seen_at is None:
        kudos.seen_at = timezone.now()
        kudos.save(update_fields=['seen_at'])
    return kudos


def unseen_kudos_count(recipient_id: str) -> int:
    return Kudos.objects.filter(
        recipient_id=recipient_id, seen_at__isnull=True,
        safety_status=SafetyStatus.APPROVED,
    ).count()


# ---------------------------------------------------------------------------
# Surprise Cubby
# ---------------------------------------------------------------------------

def send_surprise_gift(
    pairing_id: str, parent_id: str, child_id: str,
    stars: int = 0, item_key: Optional[str] = None,
    boost_multiplier: Optional[float] = None, voice_note: str = '',
) -> SurpriseGift:
    if stars > 25:
        raise ValidationError('Stars capped at 25 per gift.')
    if boost_multiplier is not None and float(boost_multiplier) > 1.5:
        raise ValidationError('Boost multiplier capped at 1.5x.')

    # 1/24h enforcement
    cutoff = timezone.now() - timedelta(hours=24)
    if SurpriseGift.objects.filter(parent_id=parent_id, created_at__gte=cutoff).exists():
        raise ValidationError('Only 1 surprise gift per 24 hours.')

    pairing = Pairing.objects.get(pairing_id=pairing_id)
    with transaction.atomic():
        gift = SurpriseGift.objects.create(
            pairing=pairing,
            parent_id=parent_id, child_id=child_id,
            stars=stars, item_key=item_key,
            boost_multiplier=Decimal(str(boost_multiplier)) if boost_multiplier else None,
            voice_note=voice_note,
            status=GiftStatus.PENDING,
        )
        # Surprise gifts also flow through the ledger so weekly caps cover them
        # alongside daily rewards (a 50-star week is a 50-star week regardless
        # of where the stars came from).
        if stars > 0:
            grant_currency(
                pairing, Currency.STARS, int(stars),
                source=LedgerSource.SURPRISE_GIFT, source_id=gift.id,
                metadata={'parent_id': parent_id},
            )
    return gift


def mark_gift_seen(gift_id: str) -> SurpriseGift:
    with transaction.atomic():
        gift = SurpriseGift.objects.select_for_update().get(id=gift_id)
        if gift.status == GiftStatus.SEEN:
            return gift
        gift.status = GiftStatus.SEEN
        gift.seen_at = timezone.now()
        gift.save(update_fields=['status', 'seen_at'])
        _maybe_kindness_event(gift.pairing)
    return gift


# ---------------------------------------------------------------------------
# Streak event helpers — internal, used by scheduler and event handlers.
# ---------------------------------------------------------------------------

def _bump_streak(pairing: Pairing, stype: str) -> FamilyStreak:
    streak, _ = FamilyStreak.objects.get_or_create(pairing=pairing, streak_type=stype)
    streak.bump()
    try:
        evaluate_achievements(pairing)
    except Exception:
        pass
    return streak


def _maybe_kindness_event(pairing: Pairing) -> None:
    """KINDNESS_ACT streak: bump once a day, BondToken cap 3/day.

    Kindness fires for ANY kudos sent (parent → child OR child → parent) and
    for any surprise gift seen. Regardless of which side did the act, the
    resulting BondToken contribution is labelled with the parent's role and
    id — the vault is "family-owned" so a single canonical role is enough
    to make the cap query simple. Don't read role=PARENT as "parent did
    this"; it's the bookkeeping label for kindness contributions.
    """
    today = timezone.now().date()
    streak, _ = FamilyStreak.objects.get_or_create(pairing=pairing, streak_type=StreakType.KINDNESS_ACT)
    if streak.last_activity_at and streak.last_activity_at.date() == today:
        # Already bumped today — still grant a token if the daily cap of 3
        # contributions has room (every kindness in [streak_today, +cap)).
        today_tokens = FamilyVaultContribution.objects.filter(
            vault__pairing=pairing,
            created_at__date=today,
            contributor_role=Role.PARENT,
        ).count()
        if today_tokens >= 3:
            return
    else:
        streak.bump()

    grant_bond_tokens(
        pairing.pairing_id,
        TOKEN_GRANT[StreakType.KINDNESS_ACT],
        contributor_id=pairing.parent_id,
        role=Role.PARENT,
    )


# ---------------------------------------------------------------------------
# Engagement scoring write-through
# ---------------------------------------------------------------------------

def record_task_completion(
    pairing_id: Optional[str], child_id: str, activity_type: str,
    engagement_score: int, signals: dict, stars_awarded: int = 0,
    task_definition_id: Optional[str] = None,
    co_adventure_id: Optional[str] = None,
    idempotency_key: Optional[str] = None,
) -> TaskCompletion:
    """Persist an engagement-scored completion + route the star reward through
    the ledger (cap-aware, idempotent).

    `idempotency_key` is the client-supplied UUID for the engagement POST.
    A replay of the same key returns the original ledger amount instead of
    re-crediting — fixes WP-4.

    Stored `stars_awarded` reflects what the ledger actually granted (may
    be less than requested when the weekly cap is reached).
    """
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first() if pairing_id else None
    co_adv = CoAdventure.objects.filter(id=co_adventure_id).first() if co_adventure_id else None

    completion = TaskCompletion.objects.create(
        pairing=pairing, child_id=child_id, activity_type=activity_type,
        engagement_score=engagement_score,
        engagement_signals_json=signals,
        stars_awarded=0,  # set below after the ledger grant
        task_definition_id=task_definition_id,
        co_adventure=co_adv,
    )

    # Apply surprise-gift boost when there's a real star reward (boost is
    # consumed only when it actually multiplies something).
    boost = consume_active_boost(pairing) if stars_awarded > 0 else 1.0
    boosted_stars = int(round(int(stars_awarded) * boost))

    actual_stars = grant_currency(
        pairing, Currency.STARS, boosted_stars,
        source=LedgerSource.ENGAGEMENT_BONUS, source_id=completion.id,
        idempotency_key=idempotency_key,
        metadata={
            'activity_type': activity_type,
            'engagement_score': engagement_score,
            'boost_multiplier': boost if boost != 1.0 else None,
        },
    )
    completion.stars_awarded = actual_stars
    completion.save(update_fields=['stars_awarded'])
    return completion


# ---------------------------------------------------------------------------
# Parent Avatar
# ---------------------------------------------------------------------------

def upsert_parent_avatar(parent_id: str, animal_key: str, color_scheme: str) -> ParentAvatar:
    avatar, _ = ParentAvatar.objects.update_or_create(
        parent_id=parent_id,
        defaults={'animal_key': animal_key, 'color_scheme': color_scheme},
    )
    Pairing.objects.filter(parent_id=parent_id).update(parent_avatar_id=avatar.id)
    return avatar
