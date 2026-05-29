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
    InfluenceAccount,
    Kudos,
    NotificationPolicy,
    OfflineGraceLog,
    Pairing,
    ParentAvatar,
    ParentPowerLog,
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


class InfluenceAccountSerializer(serializers.ModelSerializer):
    available_points = serializers.IntegerField(read_only=True)

    class Meta:
        model = InfluenceAccount
        fields = ['id', 'parent_id', 'points', 'spent_points', 'available_points', 'week_of', 'created_at']


class ParentPowerLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ParentPowerLog
        fields = ['id', 'power_type', 'used_at', 'week_of']


class SurpriseGiftSerializer(serializers.ModelSerializer):
    class Meta:
        model = SurpriseGift
        fields = '__all__'
        read_only_fields = ['status', 'seen_at', 'created_at']


class FamilyStreakSerializer(serializers.ModelSerializer):
    class Meta:
        model = FamilyStreak
        fields = '__all__'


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
