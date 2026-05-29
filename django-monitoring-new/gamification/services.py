"""Business logic for the v2 gamification surface.

Kept separate from views so unit tests can import without DRF.
All side-effecting calls use atomic blocks where the spec demands DB-level
guarantees (gift caps, power-log uniqueness, vault completion).
"""

from __future__ import annotations

import random
from datetime import timedelta
from decimal import Decimal
from typing import Optional

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone

from .models import (
    CoAdventure,
    CoAdventureStatus,
    FamilyStreak,
    FamilyVault,
    FamilyVaultContribution,
    GiftStatus,
    InfluenceAccount,
    Kudos,
    KudosType,
    NotificationPolicy,
    Pairing,
    ParentAvatar,
    ParentPowerLog,
    PowerType,
    Prize,
    PrizeRedemption,
    PrizeRedemptionStatus,
    Role,
    SafetyStatus,
    StreakType,
    SurpriseGift,
    TaskCompletion,
    TimePurchase,
    TimePurchaseStatus,
    VaultStatus,
    VoiceClip,
    _current_week_of,
)


# Spec-defined token grants per streak event
TOKEN_GRANT = {
    StreakType.SYNC_DAY: 2,
    StreakType.KINDNESS_ACT: 1,   # capped 3/day
    StreakType.CO_ADVENTURE_WIN: 5,
}

# Influence point costs per superpower (Section 3.4)
POWER_COST = {
    PowerType.STREAK_BOOST: 15,
    PowerType.GIFT_TIME: 10,
    PowerType.SURPRISE_CUBBY: 5,
    PowerType.AVATAR_IN_STORY: 20,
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
        InfluenceAccount.objects.get_or_create(
            parent_id=parent_id, week_of=_current_week_of(),
        )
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
REPEAT_GEM_CHANCE = 0.15           # slight chance of a gem on repeat completions
THREE_ACTIVITIES = {'STORY', 'DRAWING', 'FITNESS'}


def record_activity_completion(pairing_id: str, child_id: str, activity_type: str) -> dict:
    """Reward a child for finishing a main activity (reading/drawing/fitness).

    Rules:
      * First completion of an activity that day  -> +20 Stars.
      * Finishing all three (first time) that day -> +1 bonus Gem.
      * Every completion after the first of its kind that day -> 0 Stars, but a
        slight (15%) chance of a Gem.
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

    stars = 0
    gems = 0
    all_three_bonus = False
    if first_time:
        stars = DAILY_FIRST_TIME_STARS
    elif random.random() < REPEAT_GEM_CHANCE:
        gems = 1

    completion = TaskCompletion.objects.create(
        pairing=pairing,
        child_id=child_id,
        activity_type=atype,
        task_definition_id=DAILY_ACTIVITY_MARKER,
        engagement_score=0,
        engagement_signals_json={},
        stars_awarded=stars,
        gems_awarded=gems,
    )

    if first_time:
        # Distinct first-time activities finished today (each grants 20 stars).
        first_time_types = set(
            todays.filter(activity_type__in=THREE_ACTIVITIES, stars_awarded__gt=0)
            .values_list('activity_type', flat=True)
        )
        # The triad can only complete once per day — exactly on the third
        # distinct first-time activity — so awarding here is naturally single.
        if THREE_ACTIVITIES.issubset(first_time_types):
            completion.gems_awarded = completion.gems_awarded + ALL_THREE_BONUS_GEMS
            completion.save(update_fields=['gems_awarded'])
            gems = completion.gems_awarded
            all_three_bonus = True

    return {
        'activity_type': atype,
        'first_time_today': first_time,
        'stars_awarded': stars,
        'gems_awarded': gems,
        'all_three_bonus': all_three_bonus,
    }


def child_score(pairing_id: str) -> dict:
    """Aggregate the child's cumulative Stars and Gems for a pairing.

    Stars = daily-activity + engagement task rewards + surprise-gift stars +
    stars from verified co-adventures. Gems = activity-reward gems + gems from
    verified co-adventures (the joint family-quest currency). BondTokens live on
    the vault and are reported separately.
    """
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        return {'stars': 0, 'gems': 0}
    task = TaskCompletion.objects.filter(pairing=pairing).aggregate(
        s=Sum('stars_awarded'), g=Sum('gems_awarded'),
    )
    task_stars = task['s'] or 0
    task_gems = task['g'] or 0
    gift_stars = (
        SurpriseGift.objects.filter(pairing=pairing)
        .aggregate(s=Sum('stars'))['s'] or 0
    )
    verified = CoAdventure.objects.filter(
        pairing=pairing, status=CoAdventureStatus.VERIFIED,
    ).aggregate(s=Sum('reward_stars'), g=Sum('reward_gems'))
    adventure_stars = verified['s'] or 0
    adventure_gems = verified['g'] or 0
    return {
        'stars': int(task_stars + gift_stars + adventure_stars),
        'gems': int(task_gems + adventure_gems),
    }


# ---------------------------------------------------------------------------
# Shop — spending Stars/Gems
# ---------------------------------------------------------------------------

STARS_PER_HOUR = 200          # 1h of app time = 200 Stars (pro-rata by minute)
GEM_TO_STARS = 1000           # 1 Gem = 1000 Stars when paying for a prize

# Time purchases / redemptions whose Stars/Gems are considered "spent".
# DENIED rows are treated as refunded and excluded.
_SPENT_TIME_STATUSES = (TimePurchaseStatus.REQUESTED, TimePurchaseStatus.APPROVED)
_SPENT_REDEMPTION_STATUSES = (
    PrizeRedemptionStatus.REQUESTED,
    PrizeRedemptionStatus.APPROVED,
    PrizeRedemptionStatus.RECEIVED,
)


def time_cost_stars(minutes: int) -> int:
    """Stars required for `minutes` of app time (200 / hour, pro-rata)."""
    minutes = max(1, int(minutes))
    return int(round(minutes * STARS_PER_HOUR / 60))


def child_wallet(pairing_id: str) -> dict:
    """Spendable balance: earned Stars/Gems minus spends recorded by the shop."""
    earned = child_score(pairing_id)
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        return {
            'stars': 0, 'gems': 0,
            'earned_stars': 0, 'earned_gems': 0,
            'spent_stars': 0, 'spent_gems': 0,
        }
    spent_stars_time = (
        TimePurchase.objects.filter(pairing=pairing, status__in=_SPENT_TIME_STATUSES)
        .aggregate(s=Sum('stars_cost'))['s'] or 0
    )
    red = PrizeRedemption.objects.filter(
        pairing=pairing, status__in=_SPENT_REDEMPTION_STATUSES,
    ).aggregate(s=Sum('stars_spent'), g=Sum('gems_spent'))
    spent_stars = spent_stars_time + (red['s'] or 0)
    spent_gems = red['g'] or 0
    return {
        'stars': max(0, earned['stars'] - spent_stars),
        'gems': max(0, earned['gems'] - spent_gems),
        'earned_stars': earned['stars'],
        'earned_gems': earned['gems'],
        'spent_stars': spent_stars,
        'spent_gems': spent_gems,
    }


# ── Time purchases (Stars -> temporary access to a blocked app) ─────────────

def request_time_purchase(pairing_id, device_id, package_name, app_name, minutes) -> TimePurchase:
    from start_app.models import Device  # local import to avoid app-load cycles
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        raise ValidationError('Unknown pairing.')
    device = Device.objects.filter(device_id=device_id).first()
    if not device:
        raise ValidationError('Unknown device.')
    minutes = max(1, int(minutes))
    cost = time_cost_stars(minutes)
    wallet = child_wallet(pairing_id)
    if wallet['stars'] < cost:
        raise ValidationError('Not enough Stars.')
    return TimePurchase.objects.create(
        pairing=pairing, device=device,
        package_name=package_name, app_name=app_name or package_name,
        minutes=minutes, stars_cost=cost,
        status=TimePurchaseStatus.REQUESTED,
    )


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
    tp = TimePurchase.objects.get(id=purchase_id)
    if tp.status == TimePurchaseStatus.REQUESTED:
        tp.status = TimePurchaseStatus.DENIED   # refunds the Stars (excluded from spends)
        tp.save(update_fields=['status'])
    return tp


def active_time_pass_packages(device) -> set:
    """Packages with a live, approved time pass for this device (suppress block)."""
    now = timezone.now()
    return set(
        TimePurchase.objects.filter(
            device=device, status=TimePurchaseStatus.APPROVED, expires_at__gt=now,
        ).values_list('package_name', flat=True)
    )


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
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        raise ValidationError('Unknown pairing.')
    prize = Prize.objects.filter(id=prize_id, pairing=pairing, active=True).first()
    if not prize:
        raise ValidationError('Prize not found.')
    currency = (currency or 'GEMS').upper()
    wallet = child_wallet(pairing_id)
    stars_spent = 0
    gems_spent = 0
    if currency == 'STARS':
        stars_spent = prize.gem_cost * GEM_TO_STARS
        if wallet['stars'] < stars_spent:
            raise ValidationError('Not enough Stars.')
    else:
        currency = 'GEMS'
        gems_spent = prize.gem_cost
        if wallet['gems'] < gems_spent:
            raise ValidationError('Not enough Gems.')
    return PrizeRedemption.objects.create(
        pairing=pairing, prize=prize, prize_name=prize.name,
        gem_cost=prize.gem_cost, paid_currency=currency,
        stars_spent=stars_spent, gems_spent=gems_spent,
        status=PrizeRedemptionStatus.REQUESTED,
    )


def approve_redemption(redemption_id) -> PrizeRedemption:
    r = PrizeRedemption.objects.get(id=redemption_id)
    if r.status == PrizeRedemptionStatus.REQUESTED:
        r.status = PrizeRedemptionStatus.APPROVED
        r.approved_at = timezone.now()
        r.save(update_fields=['status', 'approved_at'])
    return r


def deny_redemption(redemption_id) -> PrizeRedemption:
    r = PrizeRedemption.objects.get(id=redemption_id)
    if r.status in (PrizeRedemptionStatus.REQUESTED, PrizeRedemptionStatus.APPROVED):
        r.status = PrizeRedemptionStatus.DENIED   # refunds (excluded from spends)
        r.save(update_fields=['status'])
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
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        return None
    vault = FamilyVault.objects.filter(pairing=pairing, status=VaultStatus.ACTIVE).first()
    if not vault:
        return None
    with transaction.atomic():
        vault.add_tokens(amount, contributor_id=contributor_id, contributor_role=role)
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
    """Parent claims a COMPLETE vault's reward. Marks it confirmed and starts a
    fresh ACTIVE vault (same reward/target as a default) so the cycle continues."""
    with transaction.atomic():
        vault = FamilyVault.objects.select_for_update().get(id=vault_id)
        if vault.status != VaultStatus.COMPLETE:
            raise ValidationError('Vault not yet complete.')
        vault.confirmed_at = timezone.now()
        vault.save(update_fields=['confirmed_at'])
        # Ensure a single ACTIVE vault, then open the next one.
        FamilyVault.objects.filter(
            pairing=vault.pairing, status=VaultStatus.ACTIVE,
        ).update(status=VaultStatus.PAUSED)
        FamilyVault.objects.create(
            pairing=vault.pairing,
            description=vault.description,
            target_bond_tokens=vault.target_bond_tokens,
            real_world_reward=vault.real_world_reward,
            status=VaultStatus.ACTIVE,
        )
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
    """Parent confirms — triggers reward + BondToken contribution + streak event."""
    with transaction.atomic():
        adv = CoAdventure.objects.select_for_update().get(id=adventure_id)
        if adv.status != CoAdventureStatus.CHILD_DONE:
            raise ValidationError('Child has not yet marked their half done.')
        adv.status = CoAdventureStatus.VERIFIED
        adv.parent_verified_at = timezone.now()
        if reaction_clip_id:
            adv.parent_reaction_clip_id = reaction_clip_id
        adv.save()

        # BondToken contribution + streak
        grant_bond_tokens(
            adv.pairing.pairing_id,
            TOKEN_GRANT[StreakType.CO_ADVENTURE_WIN],
            contributor_id=adv.pairing.parent_id, role=Role.PARENT,
        )
        _bump_streak(adv.pairing, StreakType.CO_ADVENTURE_WIN)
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
# Influence & Superpowers
# ---------------------------------------------------------------------------

def current_influence(parent_id: str) -> InfluenceAccount:
    week = _current_week_of()
    acct, _ = InfluenceAccount.objects.get_or_create(parent_id=parent_id, week_of=week)
    return acct


def grant_influence_points(parent_id: str, amount: int) -> InfluenceAccount:
    acct = current_influence(parent_id)
    acct.points = acct.points + amount
    acct.save(update_fields=['points'])
    return acct


def spend_influence_power(parent_id: str, power_type: str) -> ParentPowerLog:
    """Spend Influence on a superpower. Uniqueness enforced at DB layer."""
    if power_type not in POWER_COST:
        raise ValidationError(f'Unknown power: {power_type}')
    cost = POWER_COST[power_type]
    with transaction.atomic():
        acct = InfluenceAccount.objects.select_for_update().get_or_create(
            parent_id=parent_id, week_of=_current_week_of(),
        )[0]
        if acct.available_points < cost:
            raise ValidationError('Not enough Influence Points.')
        try:
            log = ParentPowerLog.objects.create(
                account=acct, power_type=power_type, week_of=acct.week_of,
            )
        except IntegrityError as exc:
            raise ValidationError('Power already used this week.') from exc
        acct.spent_points = acct.spent_points + cost
        acct.save(update_fields=['spent_points'])
    return log


def list_available_superpowers(parent_id: str) -> dict:
    acct = current_influence(parent_id)
    used = set(
        ParentPowerLog.objects.filter(account=acct, week_of=acct.week_of)
        .values_list('power_type', flat=True)
    )
    return {
        'week_of': str(acct.week_of),
        'available_points': acct.available_points,
        'powers': [
            {
                'power_type': p,
                'cost': POWER_COST[p],
                'used': p in used,
                'affordable': acct.available_points >= POWER_COST[p] and p not in used,
            }
            for p in [PowerType.STREAK_BOOST, PowerType.GIFT_TIME,
                      PowerType.SURPRISE_CUBBY, PowerType.AVATAR_IN_STORY]
        ],
    }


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
    gift = SurpriseGift.objects.create(
        pairing=pairing,
        parent_id=parent_id, child_id=child_id,
        stars=stars, item_key=item_key,
        boost_multiplier=Decimal(str(boost_multiplier)) if boost_multiplier else None,
        voice_note=voice_note,
        status=GiftStatus.PENDING,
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
    return streak


def _maybe_kindness_event(pairing: Pairing) -> None:
    """KINDNESS_ACT streak: bump once a day, BondToken cap 3/day."""
    today = timezone.now().date()
    streak, _ = FamilyStreak.objects.get_or_create(pairing=pairing, streak_type=StreakType.KINDNESS_ACT)
    if streak.last_activity_at and streak.last_activity_at.date() == today:
        # Already counted today — still grant token if under cap (cap enforced by counting today's contributions).
        today_tokens = FamilyVaultContribution.objects.filter(
            vault__pairing=pairing,
            created_at__date=today,
            contributor_role=Role.PARENT,  # Kindness tokens credited to "family", parent role used as default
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
) -> TaskCompletion:
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first() if pairing_id else None
    co_adv = CoAdventure.objects.filter(id=co_adventure_id).first() if co_adventure_id else None
    return TaskCompletion.objects.create(
        pairing=pairing, child_id=child_id, activity_type=activity_type,
        engagement_score=engagement_score,
        engagement_signals_json=signals,
        stars_awarded=stars_awarded,
        task_definition_id=task_definition_id,
        co_adventure=co_adv,
    )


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
