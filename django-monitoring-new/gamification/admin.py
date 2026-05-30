from django.contrib import admin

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
    SurpriseGift,
    TaskCompletion,
    VoiceClip,
)


for model in (
    Pairing, FamilyVault, FamilyVaultContribution, CoAdventure, Kudos,
    SurpriseGift, FamilyStreak,
    ParentAvatar, VoiceClip, NotificationPolicy, OfflineGraceLog,
    TaskCompletion,
):
    admin.site.register(model)
