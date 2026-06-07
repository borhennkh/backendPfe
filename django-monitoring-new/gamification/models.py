"""
Gamification domain models — SmartScreens Kids v2.0 Final Spec, Section 2.

Implements the dual-currency emotional economy:

  * Stars      — child solo, capped 50/week
  * Gems       — joint family-quest currency, capped 30/week
  * BondTokens — non-spendable family meter, fills FamilyVault

All entities follow the strict naming in the spec so that the TypeScript
core-service, Flutter clients, and the AI psychiatrist can all interop on
identical field names.
"""

from __future__ import annotations

import uuid
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


# ---------------------------------------------------------------------------
# Enums (Django TextChoices). All values mirror the spec exactly so payloads
# travel verbatim between services.
# ---------------------------------------------------------------------------

class AgeGroup(models.TextChoices):
    TODDLER = 'TODDLER', 'Toddler (4–6)'
    JUNIOR = 'JUNIOR', 'Junior (7–9)'
    TWEEN = 'TWEEN', 'Tween (10–12)'


class Role(models.TextChoices):
    PARENT = 'PARENT', 'Parent'
    CHILD = 'CHILD', 'Child'


class VaultStatus(models.TextChoices):
    ACTIVE = 'ACTIVE', 'Active'
    PAUSED = 'PAUSED', 'Paused'
    COMPLETE = 'COMPLETE', 'Complete'
    EXPIRED = 'EXPIRED', 'Expired'


class CoAdventureStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    CHILD_DONE = 'CHILD_DONE', 'Child done'
    VERIFIED = 'VERIFIED', 'Verified'
    EXPIRED = 'EXPIRED', 'Expired'


class KudosType(models.TextChoices):
    STICKER = 'STICKER', 'Sticker'
    VOICE_NOTE = 'VOICE_NOTE', 'Voice note'
    PRESET_ANIMATION = 'PRESET_ANIMATION', 'Preset animation'


class SafetyStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    APPROVED = 'APPROVED', 'Approved'
    BLOCKED = 'BLOCKED', 'Blocked'


class GiftStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    SEEN = 'SEEN', 'Seen'


class StreakType(models.TextChoices):
    SYNC_DAY = 'SYNC_DAY', 'Sync Day'
    KINDNESS_ACT = 'KINDNESS_ACT', 'Kindness Act'
    CO_ADVENTURE_WIN = 'CO_ADVENTURE_WIN', 'Co-Adventure Win'


# ---------------------------------------------------------------------------
# Pairing — minimal shadow record. The TypeScript core-service is the source
# of truth for pairings; this row exists so gamification can foreign-key
# without a cross-service join. It is created via /v2/gamification/internal
# /pairing-init hook (called from core-service).
# ---------------------------------------------------------------------------

class Pairing(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing_id = models.CharField(max_length=64, unique=True, help_text='Mirrors core-service pairing id')
    parent_id = models.CharField(max_length=64, db_index=True)
    child_id = models.CharField(max_length=64, db_index=True)
    bonding_enabled = models.BooleanField(default=False)
    age_group = models.CharField(
        max_length=8, choices=AgeGroup.choices, default=AgeGroup.JUNIOR
    )
    parent_avatar_id = models.UUIDField(null=True, blank=True)
    active_vault_id = models.UUIDField(null=True, blank=True)
    parent_bonding_v2_flag = models.BooleanField(default=False)
    last_parent_seen_at = models.DateTimeField(null=True, blank=True)
    last_child_seen_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['parent_id']),
            models.Index(fields=['child_id']),
        ]

    def __str__(self) -> str:  # pragma: no cover - debug helper
        return f'Pairing<{self.pairing_id}>'


# ---------------------------------------------------------------------------
# FamilyVault — joint progress meter. BondTokens are the only thing that
# fills it; they are never spendable.
# ---------------------------------------------------------------------------

class FamilyVault(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing = models.ForeignKey(Pairing, on_delete=models.CASCADE, related_name='vaults')
    description = models.TextField(blank=True, default='')
    target_bond_tokens = models.PositiveIntegerField(default=50)
    current_bond_tokens = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=16, choices=VaultStatus.choices, default=VaultStatus.ACTIVE)
    real_world_reward = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    last_reminder_sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['pairing', 'status']),
        ]

    @property
    def progress_pct(self) -> int:
        if self.target_bond_tokens == 0:
            return 0
        return min(100, int(100 * self.current_bond_tokens / self.target_bond_tokens))

    def add_tokens(self, amount: int, contributor_id: str, contributor_role: str) -> None:
        """Atomically grant BondTokens. Caller is responsible for transaction wrapping."""
        if amount <= 0 or self.status != VaultStatus.ACTIVE:
            return
        self.current_bond_tokens = min(
            self.target_bond_tokens, self.current_bond_tokens + amount
        )
        if self.current_bond_tokens >= self.target_bond_tokens:
            self.status = VaultStatus.COMPLETE
            self.completed_at = timezone.now()
        self.save(update_fields=['current_bond_tokens', 'status', 'completed_at'])
        FamilyVaultContribution.objects.create(
            vault=self,
            contributor_id=contributor_id,
            contributor_role=contributor_role,
            tokens_added=amount,
        )


class FamilyVaultContribution(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    vault = models.ForeignKey(FamilyVault, on_delete=models.CASCADE, related_name='contributions')
    contributor_id = models.CharField(max_length=64)
    contributor_role = models.CharField(max_length=8, choices=Role.choices)
    tokens_added = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


# ---------------------------------------------------------------------------
# CoAdventure — dual-completion mission. Neither half pays out alone.
# ---------------------------------------------------------------------------

class CoAdventure(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing = models.ForeignKey(Pairing, on_delete=models.CASCADE, related_name='co_adventures')
    task_definition_id = models.CharField(max_length=64, null=True, blank=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    child_completed_at = models.DateTimeField(null=True, blank=True)
    parent_verified_at = models.DateTimeField(null=True, blank=True)
    parent_reaction_clip_id = models.UUIDField(null=True, blank=True)
    status = models.CharField(
        max_length=16, choices=CoAdventureStatus.choices, default=CoAdventureStatus.PENDING
    )
    reward_stars = models.PositiveIntegerField(default=0)
    reward_gems = models.PositiveIntegerField(default=0)
    age_group_required = models.CharField(
        max_length=8, choices=AgeGroup.choices, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['pairing', 'status']),
        ]


# ---------------------------------------------------------------------------
# Kudos — non-currency emotional acknowledgements.
# ---------------------------------------------------------------------------

class Kudos(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing = models.ForeignKey(Pairing, on_delete=models.CASCADE, related_name='kudos')
    sender_id = models.CharField(max_length=64)
    sender_role = models.CharField(max_length=8, choices=Role.choices)
    recipient_id = models.CharField(max_length=64, db_index=True)
    type = models.CharField(max_length=20, choices=KudosType.choices)
    media_url = models.URLField(max_length=512, null=True, blank=True)
    preset_key = models.CharField(max_length=64, null=True, blank=True)
    message = models.TextField(null=True, blank=True)
    safety_status = models.CharField(
        max_length=10, choices=SafetyStatus.choices, default=SafetyStatus.APPROVED,
        help_text='Voice-note kudos must pass safety review; non-voice are auto-approved.'
    )
    sent_at = models.DateTimeField(auto_now_add=True)
    seen_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['recipient_id', 'seen_at']),
            models.Index(fields=['pairing', '-sent_at']),
        ]


# ---------------------------------------------------------------------------
# Date helper (kept for general use; was the Influence weekly-budget anchor).
# ---------------------------------------------------------------------------

def _current_week_of(now=None) -> 'date':
    now = now or timezone.now()
    monday = now - timedelta(days=now.weekday())
    return monday.date()


# ---------------------------------------------------------------------------
# SurpriseGift — parent → child morale boost. Capped to 1/24h, 25 stars max.
# ---------------------------------------------------------------------------

class SurpriseGift(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing = models.ForeignKey(Pairing, on_delete=models.CASCADE, related_name='gifts')
    parent_id = models.CharField(max_length=64, db_index=True)
    child_id = models.CharField(max_length=64, db_index=True)
    stars = models.PositiveSmallIntegerField(
        default=0, validators=[MaxValueValidator(25)],
    )
    item_key = models.CharField(max_length=64, null=True, blank=True)
    boost_multiplier = models.DecimalField(
        max_digits=3, decimal_places=2, null=True, blank=True,
        help_text='Up to 1.5x',
    )
    voice_note = models.TextField(blank=True, default='')
    status = models.CharField(max_length=10, choices=GiftStatus.choices, default=GiftStatus.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    seen_at = models.DateTimeField(null=True, blank=True)
    # Set when the boost_multiplier has been applied to a subsequent reward.
    # `boost_consumed_at IS NULL AND boost_multiplier IS NOT NULL` = active.
    boost_consumed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['parent_id', '-created_at']),
        ]
        constraints = [
            models.CheckConstraint(check=Q(stars__lte=25), name='gift_stars_lte_25'),
        ]

    def clean(self):
        """Belt-and-braces: enforce 1/24h cap at the model level too."""
        super().clean()
        if self.stars > 25:
            raise ValidationError({'stars': 'Surprise gifts cannot exceed 25 Stars.'})
        if self.boost_multiplier is not None and float(self.boost_multiplier) > 1.5:
            raise ValidationError({'boost_multiplier': 'Boost multiplier cannot exceed 1.5x.'})

        # 1 gift / parent / 24h
        if self._state.adding:
            since = timezone.now() - timedelta(hours=24)
            recent = SurpriseGift.objects.filter(
                parent_id=self.parent_id, created_at__gte=since,
            ).exists()
            if recent:
                raise ValidationError('Surprise gift throttle: 1 per 24 hours.')


# ---------------------------------------------------------------------------
# FamilyStreak — unified streak entity, replaces legacy Streak.
# ---------------------------------------------------------------------------

class FamilyStreak(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing = models.ForeignKey(Pairing, on_delete=models.CASCADE, related_name='streaks')
    streak_type = models.CharField(max_length=20, choices=StreakType.choices)
    current_count = models.PositiveIntegerField(default=0)
    longest_count = models.PositiveIntegerField(default=0)
    last_activity_at = models.DateTimeField(null=True, blank=True)
    broken_at = models.DateTimeField(null=True, blank=True)
    # Loss-aversion warning (Tier 2 / Phase H): set when the kid was warned
    # their streak is about to break. Prevents repeated warnings within the
    # same break window (a streak only warns once per idle stretch).
    last_warning_sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['pairing', 'streak_type'], name='uniq_streak_pairing_type'
            ),
        ]

    def bump(self) -> None:
        self.current_count += 1
        if self.current_count > self.longest_count:
            self.longest_count = self.current_count
        self.last_activity_at = timezone.now()
        self.broken_at = None
        self.save(update_fields=['current_count', 'longest_count', 'last_activity_at', 'broken_at'])


# ---------------------------------------------------------------------------
# ParentAvatar — story-injection identity.
# ---------------------------------------------------------------------------

class ParentAvatar(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    parent_id = models.CharField(max_length=64, unique=True)
    animal_key = models.CharField(max_length=32, default='WISE_OWL')
    color_scheme = models.CharField(max_length=32, default='warm_amber')
    voice_clip_ids = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)


# ---------------------------------------------------------------------------
# VoiceClip — async safety-gated audio. NEVER delivered to a child until
# safety_status=APPROVED.
# ---------------------------------------------------------------------------

class VoiceClip(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner_id = models.CharField(max_length=64, db_index=True)
    owner_role = models.CharField(max_length=8, choices=Role.choices)
    audio_url = models.URLField(max_length=512)
    transcription = models.TextField(null=True, blank=True)
    safety_status = models.CharField(
        max_length=10, choices=SafetyStatus.choices, default=SafetyStatus.PENDING,
    )
    duration_seconds = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)


# ---------------------------------------------------------------------------
# NotificationPolicy — per-pairing nudge throttle + quiet hours.
# ---------------------------------------------------------------------------

class NotificationPolicy(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing = models.OneToOneField(Pairing, on_delete=models.CASCADE, related_name='notification_policy')
    max_parent_nudges_per_day = models.PositiveSmallIntegerField(default=3)
    quiet_hours_start = models.PositiveSmallIntegerField(default=21)
    quiet_hours_end = models.PositiveSmallIntegerField(default=8)
    last_nudge_at = models.DateTimeField(null=True, blank=True)
    nudges_today = models.PositiveSmallIntegerField(default=0)
    nudges_day = models.DateField(null=True, blank=True)

    def can_send_nudge(self, now=None) -> bool:
        """Quiet-hours + daily-cap gate. UTC."""
        now = now or timezone.now()
        hour = now.hour
        start, end = self.quiet_hours_start, self.quiet_hours_end
        if start < end:
            in_quiet = start <= hour < end
        else:  # wrap-around 21→8
            in_quiet = hour >= start or hour < end
        if in_quiet:
            return False
        today = now.date()
        if self.nudges_day == today and self.nudges_today >= self.max_parent_nudges_per_day:
            return False
        return True

    def record_nudge(self) -> None:
        now = timezone.now()
        today = now.date()
        if self.nudges_day != today:
            self.nudges_day = today
            self.nudges_today = 0
        self.nudges_today += 1
        self.last_nudge_at = now
        self.save(update_fields=['nudges_today', 'nudges_day', 'last_nudge_at'])


# ---------------------------------------------------------------------------
# OfflineGraceLog — 1 missed day per 7 forgiven by streak engine.
# ---------------------------------------------------------------------------

class OfflineGraceLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    child_id = models.CharField(max_length=64, db_index=True)
    missed_date = models.DateField()
    grace_applied = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['child_id', 'missed_date'], name='uniq_grace_child_date'
            ),
        ]


# ---------------------------------------------------------------------------
# TaskCompletion — minimal record so engagement scoring + psychiatrist have
# a place to write. The real authoritative TaskCompletion lives in NestJS;
# this row mirrors the engagement_score & engagement_signals_json.
# ---------------------------------------------------------------------------

class TaskCompletion(models.Model):
    ACTIVITY_CHOICES = [
        ('STORY', 'Story'),
        ('DRAWING', 'Drawing'),
        ('FITNESS', 'Fitness'),
        ('OTHER', 'Other'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing = models.ForeignKey(Pairing, on_delete=models.SET_NULL, related_name='task_completions', null=True)
    child_id = models.CharField(max_length=64, db_index=True)
    activity_type = models.CharField(max_length=12, choices=ACTIVITY_CHOICES)
    task_definition_id = models.CharField(max_length=64, null=True, blank=True)
    co_adventure = models.ForeignKey(CoAdventure, on_delete=models.SET_NULL, null=True, blank=True)
    engagement_score = models.PositiveSmallIntegerField(
        default=0, validators=[MaxValueValidator(100)],
    )
    engagement_signals_json = models.JSONField(default=dict)
    stars_awarded = models.PositiveSmallIntegerField(default=0)
    gems_awarded = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['child_id', '-created_at']),
        ]


# ---------------------------------------------------------------------------
# Shop — the child spends Stars/Gems.
#   * Stars  -> temporary time on a blocked app (parent-approved).
#   * Gems   -> a real-life prize the parent has defined (1 gem = 1000 stars).
# Balances are computed as earned (Stars/Gems totals) minus the spends recorded
# here; a DENIED request is treated as refunded (excluded from spends).
# ---------------------------------------------------------------------------

class TimePurchaseStatus(models.TextChoices):
    REQUESTED = 'REQUESTED', 'Requested'
    APPROVED = 'APPROVED', 'Approved'
    DENIED = 'DENIED', 'Denied'


class TimePassMode(models.TextChoices):
    """Approval mode for a single app's time-pass purchases.

    * AUTO — kid can self-serve, parent has pre-authorised: spend Stars,
      app unlocks immediately for the requested duration.
    * ASK  — kid must wait for explicit parent approval (legacy behaviour).
    """
    AUTO = 'AUTO', 'Auto-approve'
    ASK  = 'ASK',  'Require approval'


# Module-level default used when no policy row matches the package/pairing.
# AUTO matches the "instant" UX the shop should default to; parents can flag
# specific apps as ASK from their PrizeShop settings.
DEFAULT_TIME_PASS_MODE = TimePassMode.AUTO


class TimePassPolicy(models.Model):
    """Per-app override of the time-pass approval mode.

    Lookup (see services.resolve_time_pass_mode):
      1. Row matching (pairing, package_name) → its mode.
      2. Row matching (pairing, '') = pairing-wide default → its mode.
      3. DEFAULT_TIME_PASS_MODE.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing = models.ForeignKey(
        Pairing, on_delete=models.CASCADE, related_name='time_pass_policies',
    )
    # Empty string = pairing-wide default; non-empty = override for that package.
    package_name = models.CharField(max_length=255, blank=True, default='')
    mode = models.CharField(
        max_length=8, choices=TimePassMode.choices, default=TimePassMode.AUTO,
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['pairing', 'package_name'],
                name='uniq_timepass_policy_pairing_package',
            ),
        ]
        indexes = [
            models.Index(fields=['pairing', 'package_name']),
        ]


class TimePurchase(models.Model):
    """A child request to spend Stars for temporary access to a blocked app."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing = models.ForeignKey(Pairing, on_delete=models.CASCADE, related_name='time_purchases')
    device = models.ForeignKey('start_app.Device', on_delete=models.CASCADE, related_name='time_purchases')
    package_name = models.CharField(max_length=255)
    app_name = models.CharField(max_length=255, blank=True, default='')
    minutes = models.PositiveIntegerField(default=60)
    stars_cost = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=10, choices=TimePurchaseStatus.choices, default=TimePurchaseStatus.REQUESTED)
    requested_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    @property
    def is_active(self) -> bool:
        return (
            self.status == TimePurchaseStatus.APPROVED
            and self.expires_at is not None
            and self.expires_at > timezone.now()
        )


class Prize(models.Model):
    """A real-life reward the parent defines, priced in Gems."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing = models.ForeignKey(Pairing, on_delete=models.CASCADE, related_name='prizes')
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True, default='')
    gem_cost = models.PositiveIntegerField(default=1)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)


class PrizeRedemptionStatus(models.TextChoices):
    REQUESTED = 'REQUESTED', 'Requested'        # awaiting parent confirmation
    APPROVED = 'APPROVED', 'Approved'           # parent confirmed; awaiting child receipt
    RECEIVED = 'RECEIVED', 'Received'           # child confirmed they got it
    DENIED = 'DENIED', 'Denied'                 # parent rejected -> refunded


class PrizeRedemption(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing = models.ForeignKey(Pairing, on_delete=models.CASCADE, related_name='redemptions')
    prize = models.ForeignKey(Prize, on_delete=models.SET_NULL, null=True, blank=True, related_name='redemptions')
    prize_name = models.CharField(max_length=120)        # snapshot for history
    gem_cost = models.PositiveIntegerField(default=0)    # snapshot of price in gems
    paid_currency = models.CharField(max_length=8, choices=[('GEMS', 'Gems'), ('STARS', 'Stars')], default='GEMS')
    stars_spent = models.PositiveIntegerField(default=0)
    gems_spent = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=10, choices=PrizeRedemptionStatus.choices, default=PrizeRedemptionStatus.REQUESTED)
    requested_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    received_at = models.DateTimeField(null=True, blank=True)


# ---------------------------------------------------------------------------
# CurrencyLedger — append-only record of every Star / Gem / BondToken
# grant or spend. Single source of truth for the wallet, weekly cap and
# idempotency guarantees.
#
# Why a ledger:
#   * Wallet is SUM(delta) per (pairing, currency) — O(log N) with the
#     compound index below. Replaces the multi-table aggregate that used
#     to scan TaskCompletion + SurpriseGift + CoAdventure on every read.
#   * Weekly cap = SUM(delta>0) since this week's Monday — same index.
#   * idempotency_key is UNIQUE (when present), so a retried POST never
#     double-credits.
#   * Spends use select_for_update on the Pairing row to serialize
#     concurrent buys — fixes the double-spend race.
#
# Refunds are written as new positive rows with source=*_REFUND so the
# ledger stays append-only and the sum reflects reality.
# ---------------------------------------------------------------------------

class Currency(models.TextChoices):
    STARS = 'STARS', 'Stars'
    GEMS = 'GEMS', 'Gems'
    BOND_TOKENS = 'BOND_TOKENS', 'Bond Tokens'


class LedgerSource(models.TextChoices):
    DAILY_ACTIVITY = 'DAILY_ACTIVITY', 'Daily activity reward'
    ENGAGEMENT_BONUS = 'ENGAGEMENT_BONUS', 'Engagement-scored bonus'
    SURPRISE_GIFT = 'SURPRISE_GIFT', 'Surprise gift from parent'
    CO_ADVENTURE = 'CO_ADVENTURE', 'Verified co-adventure'
    VAULT_GRANT = 'VAULT_GRANT', 'BondToken grant to vault'
    VAULT_EXPIRY_CONSOLATION = 'VAULT_EXPIRY_CONSOLATION', 'Expired-vault consolation'
    TIME_PASS_SPEND = 'TIME_PASS_SPEND', 'Time pass spend'
    TIME_PASS_REFUND = 'TIME_PASS_REFUND', 'Time pass refund (denied)'
    PRIZE_SPEND = 'PRIZE_SPEND', 'Prize redemption spend'
    PRIZE_REFUND = 'PRIZE_REFUND', 'Prize redemption refund (denied)'
    BACKFILL = 'BACKFILL', 'Historical backfill (pre-ledger data)'


# Spec section 2 — never enforced before the ledger existed. None = uncapped.
WEEKLY_CAPS = {
    Currency.STARS: 200,
    Currency.GEMS: 100,
    Currency.BOND_TOKENS: None,  # vault progress is uncapped by design
}


# ---------------------------------------------------------------------------
# RepeatActivityCounter — per-child, per-activity counter for the pity-gem
# mechanic. Each repeat completion of an activity bumps the counter; every
# Nth bump guarantees a gem, replacing the old `random.random() < 0.15`
# drop that gave the kid no agency or visible progress.
# ---------------------------------------------------------------------------

PITY_GEM_THRESHOLD = 7   # 7 repeats → 1 guaranteed gem per activity type


# ---------------------------------------------------------------------------
# ChildAchievement — per-pairing unlock state. Achievement *definitions* live
# in Python (`services.ACHIEVEMENTS`) so a new badge can be shipped without a
# migration; only the unlocked-at row per (pairing, key) is persisted.
# ---------------------------------------------------------------------------

class ChildAchievement(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing = models.ForeignKey(Pairing, on_delete=models.CASCADE, related_name='achievements')
    achievement_key = models.CharField(max_length=48)
    unlocked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['pairing', 'achievement_key'],
                name='uniq_child_achievement',
            ),
        ]
        indexes = [
            models.Index(fields=['pairing', '-unlocked_at']),
        ]


class RepeatActivityCounter(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    child_id = models.CharField(max_length=64, db_index=True)
    activity_type = models.CharField(max_length=12)
    count = models.PositiveIntegerField(default=0)
    last_updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['child_id', 'activity_type'],
                name='uniq_repeat_counter_child_activity',
            ),
        ]


# ---------------------------------------------------------------------------
# ChildDailyQuest — per-child, per-day quest instance. Catalog of templates
# lives in Python (`services.QUEST_CATALOG`); only the active instances and
# their completion state are persisted.
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# CustomTask — parent-defined off-platform tasks ("brush teeth", "tidy
# room") that grant Stars when the kid claims them. Tier 3 / Phase M.
#
# Frequency controls how often a single task can be re-claimed:
#   DAILY   — once per UTC day
#   WEEKLY  — once per Monday-anchored week
#   ONE_TIME — once ever; the task auto-deactivates on first claim
# ---------------------------------------------------------------------------

class CustomTaskFrequency(models.TextChoices):
    DAILY = 'DAILY', 'Daily'
    WEEKLY = 'WEEKLY', 'Weekly'
    ONE_TIME = 'ONE_TIME', 'One time'


# ---------------------------------------------------------------------------
# DeviceToken — push notification target registry. Tier 3 / Phase O.
# A user (parent or child) can have many tokens (multiple devices, or token
# rotation). The dispatch layer (services.send_push) iterates the active set
# for an owner_id. Stale tokens are pruned when FCM returns InvalidRegistration.
# ---------------------------------------------------------------------------

class DeviceTokenPlatform(models.TextChoices):
    ANDROID = 'ANDROID', 'Android'
    IOS = 'IOS', 'iOS'
    WEB = 'WEB', 'Web'


class DeviceToken(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner_id = models.CharField(max_length=64, db_index=True)
    owner_role = models.CharField(max_length=8, choices=Role.choices)
    token = models.CharField(max_length=512, unique=True)
    platform = models.CharField(
        max_length=8, choices=DeviceTokenPlatform.choices,
        default=DeviceTokenPlatform.ANDROID,
    )
    registered_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['owner_id', 'revoked_at']),
        ]


class CustomTask(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing = models.ForeignKey(Pairing, on_delete=models.CASCADE, related_name='custom_tasks')
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True, default='')
    emoji = models.CharField(max_length=8, blank=True, default='✅')
    reward_stars = models.PositiveSmallIntegerField(default=5)
    reward_gems = models.PositiveSmallIntegerField(default=0)
    frequency = models.CharField(
        max_length=10, choices=CustomTaskFrequency.choices,
        default=CustomTaskFrequency.DAILY,
    )
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['pairing', 'active']),
        ]


class CustomTaskClaim(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey(CustomTask, on_delete=models.CASCADE, related_name='claims')
    claimed_at = models.DateTimeField(auto_now_add=True)
    stars_awarded = models.PositiveSmallIntegerField(default=0)
    gems_awarded = models.PositiveSmallIntegerField(default=0)

    class Meta:
        indexes = [
            models.Index(fields=['task', '-claimed_at']),
        ]


class ChildDailyQuest(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing = models.ForeignKey(Pairing, on_delete=models.CASCADE, related_name='daily_quests')
    quest_key = models.CharField(max_length=48)
    quest_date = models.DateField(db_index=True)
    target = models.PositiveSmallIntegerField(default=1)
    reward_stars = models.PositiveSmallIntegerField(default=0)
    reward_gems = models.PositiveSmallIntegerField(default=0)
    completed_at = models.DateTimeField(null=True, blank=True)
    reward_granted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['pairing', 'quest_key', 'quest_date'],
                name='uniq_quest_per_day',
            ),
        ]
        indexes = [
            models.Index(fields=['pairing', 'quest_date']),
        ]


class CurrencyLedger(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pairing = models.ForeignKey(Pairing, on_delete=models.CASCADE, related_name='ledger')
    currency = models.CharField(max_length=12, choices=Currency.choices)
    delta = models.IntegerField(
        help_text='Positive = grant, negative = spend. Never zero.',
    )
    source = models.CharField(max_length=32, choices=LedgerSource.choices)
    source_id = models.CharField(
        max_length=64, blank=True, default='',
        help_text='ID of the row this ledger entry was created for (TaskCompletion.id, TimePurchase.id, etc.). Free-form string.',
    )
    idempotency_key = models.CharField(
        max_length=80, null=True, blank=True, unique=True,
        help_text='Client-supplied UUID. UNIQUE — replays return prior amount instead of re-crediting.',
    )
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        # Wallet read: WHERE pairing=X AND currency=Y → index range scan.
        # Weekly cap read: WHERE pairing=X AND currency=Y AND created_at >= week_start.
        # delta sign is filtered in Python (cheap) so a single index serves both.
        indexes = [
            models.Index(fields=['pairing', 'currency', '-created_at']),
        ]
        constraints = [
            models.CheckConstraint(
                check=~Q(delta=0), name='ledger_delta_nonzero',
            ),
        ]
