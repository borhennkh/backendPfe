"""URL routing for /api/v2/gamification/* and /api/v2/core/*"""

from django.urls import path

from . import views

app_name = 'gamification'

urlpatterns = [
    # Bonding config + pairing init
    path('internal/pairing-init', views.internal_pairing_init, name='pairing-init'),
    path('core/pairing/<str:pairing_id>/bonding-config', views.bonding_config, name='bonding-config'),
    path('core/pairing/<str:pairing_id>/enable-bonding', views.enable_bonding, name='enable-bonding'),

    # Vault
    path('vault', views.vault_create, name='vault-create'),
    path('vault/<uuid:vault_id>/contribute', views.vault_contribute, name='vault-contribute'),
    path('vault/<uuid:vault_id>/confirm-reward', views.vault_confirm, name='vault-confirm'),
    path('vault/<uuid:vault_id>/history', views.vault_history, name='vault-history'),
    path('vault/<str:pairing_id>', views.vault_for_pairing, name='vault-for-pairing'),

    # Co-Adventure
    path('co-adventure', views.co_adventure_create, name='co-adventure-create'),
    path('co-adventure/<uuid:adventure_id>/child-complete', views.co_adventure_child_complete, name='co-adventure-child-complete'),
    path('co-adventure/<uuid:adventure_id>/parent-verify', views.co_adventure_parent_verify, name='co-adventure-parent-verify'),
    path('co-adventure/log/<str:pairing_id>', views.co_adventure_log, name='co-adventure-log'),
    path('co-adventure/active/<str:pairing_id>', views.co_adventure_active, name='co-adventure-active'),

    # Kudos - static and uuid routes precede str path-param.
    path('kudos', views.kudos_send, name='kudos-send'),
    path('kudos/unseen/<str:recipient_id>', views.kudos_unseen_count, name='kudos-unseen'),
    path('kudos/<uuid:kudos_id>/seen', views.kudos_seen, name='kudos-seen'),
    path('kudos/<str:pairing_id>', views.kudos_for_pairing, name='kudos-for-pairing'),

    # Influence - static routes precede catch-all <str:parent_id>.
    path('influence/spend', views.influence_spend, name='influence-spend'),
    path('influence/grant', views.influence_grant, name='influence-grant'),
    path('influence/superpowers/<str:parent_id>', views.influence_superpowers, name='influence-superpowers'),
    path('influence/avatar/<str:parent_id>', views.influence_avatar, name='influence-avatar'),
    path('influence/<str:parent_id>', views.influence_for_parent, name='influence-for-parent'),

    # Surprise Cubby
    path('surprise', views.surprise_send, name='surprise-send'),
    path('surprise/history/<str:pairing_id>', views.surprise_history, name='surprise-history'),
    path('surprise/<uuid:gift_id>/seen', views.surprise_seen, name='surprise-seen'),

    # Streaks
    path('streak/event', views.streak_event, name='streak-event'),
    path('streak/<str:pairing_id>', views.streak_for_pairing, name='streak-for-pairing'),

    # Engagement scoring
    path('engagement/score', views.engagement_score, name='engagement-score'),

    # Voice clips
    path('voice-clips/<uuid:clip_id>/review', views.voice_clip_review, name='voice-clip-review'),
    path('voice-clips/<str:parent_id>', views.voice_clips_for_parent, name='voice-clips'),

    # Avatar
    path('avatar', views.avatar_upsert, name='avatar-upsert'),
    path('avatar/<str:parent_id>', views.avatar_for_parent, name='avatar-for-parent'),

    # Notification policy
    path('notification-policy/<str:pairing_id>', views.notification_policy, name='notification-policy'),
]
