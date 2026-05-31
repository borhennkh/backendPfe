"""DRF serializers for the gamification surface.

Field names mirror the spec. Snake-case in JSON for consistency with the
existing monitoring service. Flutter clients map field-by-field.
"""

from rest_framework import serializers

from .models import (
    CoAdventure,
    FamilyStreak,
    FamilyVault,
    FamilyVaultContribution,
    Kudos,
    NotificationPolicy,
    OfflineGraceLog,
    Pairing,
    ParentAvatar,
    Prize,
    PrizeRedemption,
    SurpriseGift,
    TaskCompletion,
    TimePurchase,
    VoiceClip,
)


class PairingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pairing
        fields = '__all__'


class FamilyVaultContributionSerializer(serializers.ModelSerializer):
    class Meta:
        model = FamilyVaultContribution
        fields = ['id', 'contributor_id', 'contributor_role', 'tokens_added', 'created_at']


class FamilyVaultSerializer(serializers.ModelSerializer):
    contributions = FamilyVaultContributionSerializer(many=True, read_only=True)
    progress_pct = serializers.IntegerField(read_only=True)

    class Meta:
        model = FamilyVault
        fields = [
            'id', 'pairing', 'description', 'target_bond_tokens', 'current_bond_tokens',
            'status', 'real_world_reward', 'created_at', 'completed_at', 'confirmed_at',
            'last_reminder_sent_at', 'progress_pct', 'contributions',
        ]
        read_only_fields = [
            'current_bond_tokens', 'status', 'completed_at',
            'confirmed_at', 'last_reminder_sent_at',
        ]


class CoAdventureSerializer(serializers.ModelSerializer):
    class Meta:
        model = CoAdventure
        fields = '__all__'
        read_only_fields = [
            'status', 'child_completed_at', 'parent_verified_at',
            'parent_reaction_clip_id', 'created_at',
        ]


class KudosSerializer(serializers.ModelSerializer):
    class Meta:
        model = Kudos
        fields = '__all__'
        read_only_fields = ['safety_status', 'seen_at', 'sent_at']


class SurpriseGiftSerializer(serializers.ModelSerializer):
    class Meta:
        model = SurpriseGift
        fields = '__all__'
        read_only_fields = ['status', 'seen_at', 'created_at']


class FamilyStreakSerializer(serializers.ModelSerializer):
    # Visual milestone (Tier 3 / Phase J) — derived from current_count, no
    # schema change. Kid UI renders the emoji as a flame above the streak.
    tier = serializers.SerializerMethodField()
    tier_label = serializers.SerializerMethodField()
    tier_emoji = serializers.SerializerMethodField()
    days_to_next_tier = serializers.SerializerMethodField()

    class Meta:
        model = FamilyStreak
        fields = '__all__'

    # Tier breakpoints — keep in sync with services.streak_tier_for.
    @staticmethod
    def _tier_info(count):
        # (threshold, key, label, emoji)
        tiers = [
            (30, 'DIAMOND', 'Diamond', '💎'),
            (14, 'GOLD',    'Gold',    '🥇'),
            (7,  'SILVER',  'Silver',  '🥈'),
            (3,  'BRONZE',  'Bronze',  '🥉'),
            (0,  'NONE',    'No tier', '✨'),
        ]
        for threshold, key, label, emoji in tiers:
            if count >= threshold:
                return threshold, key, label, emoji
        return 0, 'NONE', 'No tier', '✨'

    def get_tier(self, obj):
        return self._tier_info(obj.current_count)[1]

    def get_tier_label(self, obj):
        return self._tier_info(obj.current_count)[2]

    def get_tier_emoji(self, obj):
        return self._tier_info(obj.current_count)[3]

    def get_days_to_next_tier(self, obj):
        thresholds = [3, 7, 14, 30]
        for t in thresholds:
            if obj.current_count < t:
                return t - obj.current_count
        return 0  # already at top tier — no further milestone


class ParentAvatarSerializer(serializers.ModelSerializer):
    class Meta:
        model = ParentAvatar
        fields = '__all__'
        read_only_fields = ['created_at']


class VoiceClipSerializer(serializers.ModelSerializer):
    class Meta:
        model = VoiceClip
        fields = '__all__'
        read_only_fields = ['safety_status', 'transcription', 'reviewed_at', 'created_at']


class NotificationPolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPolicy
        fields = '__all__'


class OfflineGraceLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfflineGraceLog
        fields = '__all__'


class TaskCompletionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaskCompletion
        fields = '__all__'


class TimePurchaseSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = TimePurchase
        fields = [
            'id', 'package_name', 'app_name', 'minutes', 'stars_cost',
            'status', 'requested_at', 'approved_at', 'expires_at', 'is_active',
        ]


class PrizeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Prize
        fields = ['id', 'name', 'description', 'gem_cost', 'active', 'created_at']


class PrizeRedemptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrizeRedemption
        fields = [
            'id', 'prize', 'prize_name', 'gem_cost', 'paid_currency',
            'stars_spent', 'gems_spent', 'status',
            'requested_at', 'approved_at', 'received_at',
        ]


class BondingConfigSerializer(serializers.Serializer):
    """Mirrors `/core/pairing/:id/bonding-config` return shape."""
    bondingEnabled = serializers.BooleanField()
    ageGroup = serializers.ChoiceField(choices=['TODDLER', 'JUNIOR', 'TWEEN'])
    parentAvatarId = serializers.CharField(allow_null=True, required=False)
    activeVaultId = serializers.CharField(allow_null=True, required=False)


class EngagementSignalsSerializer(serializers.Serializer):
    """Payload accepted by /v2/gamification/engagement/score."""
    child_id = serializers.CharField()
    activity_type = serializers.ChoiceField(choices=['STORY', 'DRAWING', 'FITNESS'])
    signals = serializers.DictField()
    task_definition_id = serializers.CharField(required=False, allow_null=True)
    co_adventure_id = serializers.CharField(required=False, allow_null=True)
