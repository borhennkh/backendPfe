from django.contrib import admin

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
    SurpriseGift,
    TaskCompletion,
    VoiceClip,
)


for model in (
    Pairing, FamilyVault, FamilyVaultContribution, CoAdventure, Kudos,
    InfluenceAccount, ParentPowerLog, SurpriseGift, FamilyStreak,
    ParentAvatar, VoiceClip, NotificationPolicy, OfflineGraceLog,
    TaskCompletion,
):
    admin.site.register(model)
