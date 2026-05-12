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
from django.db import IntegrityError, transaction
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
    Role,
    SafetyStatus,
    StreakType,
    SurpriseGift,
    TaskCompletion,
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
    with transaction.atomic():
        pairing, created = Pairing.objects.get_or_create(
            pairing_id=pairing_id,
            defaults={
                'parent_id': parent_id,
                'child_id': child_id,
                'age_group': age_group,
                'bonding_enabled': False,
            },
        )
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


def confirm_vault_reward(vault_id: str) -> FamilyVault:
    vault = FamilyVault.objects.get(id=vault_id)
    if vault.status != VaultStatus.COMPLETE:
        raise ValidationError('Vault not yet complete.')
    vault.confirmed_at = timezone.now()
    vault.save(update_fields=['confirmed_at'])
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
