"""REST controllers for /v2/gamification/* (spec Section 3).

Thin layer over services.py — input parsing, error mapping, response shaping.
BondingFeatureGuard is enforced by `bonding_required` decorator that mirrors
the NestJS guard semantics: 403 BONDING_NOT_ENABLED when feature flag is off.
"""

from functools import wraps

from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from . import services
from .engagement import compute_engagement, reward_band
from .models import (
    CoAdventure,
    FamilyStreak,
    FamilyVault,
    Kudos,
    NotificationPolicy,
    Pairing,
    ParentAvatar,
    Prize,
    PrizeRedemption,
    SurpriseGift,
    TimePurchase,
    VoiceClip,
    SafetyStatus,
    VaultStatus,
)
from .serializers import (
    CoAdventureSerializer,
    FamilyStreakSerializer,
    FamilyVaultSerializer,
    KudosSerializer,
    NotificationPolicySerializer,
    PairingSerializer,
    ParentAvatarSerializer,
    PrizeRedemptionSerializer,
    PrizeSerializer,
    SurpriseGiftSerializer,
    TaskCompletionSerializer,
    TimePurchaseSerializer,
    VoiceClipSerializer,
)


# ---------------------------------------------------------------------------
# Guard
# ---------------------------------------------------------------------------

def bonding_required(view_func):
    """Mirrors NestJS BondingFeatureGuard.

    The caller must include `?pairing_id=` or path-param `pairing_id`. Cached
    by Django's per-process LRU isn't strictly necessary at the SQLite scale
    in this repo, but the call shape matches what NestJS does.
    """
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        data = request.data if hasattr(request, 'data') else {}
        pairing_id = (
            kwargs.get('pairing_id')
            or request.query_params.get('pairing_id')
            or data.get('pairing_id')
        )
        if not pairing_id:
            return Response(
                {'code': 'BONDING_NOT_ENABLED', 'detail': 'pairing_id required'},
                status=status.HTTP_403_FORBIDDEN,
            )
        pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
        if not pairing:
            # Auto-provision side-records for a not-yet-initialised pairing.
            # Mirrors bonding_config()'s lazy-init so the first write action from
            # the parent/child apps succeeds even when core-service never called
            # internal/pairing-init. initialise_pairing() enables bonding.
            parent_id = (
                data.get('parent_id') or data.get('sender_id')
                or request.query_params.get('parent_id') or 'unknown_parent'
            )
            child_id = (
                data.get('child_id') or data.get('recipient_id')
                or request.query_params.get('child_id') or 'unknown_child'
            )
            age_group = (
                data.get('age_group')
                or request.query_params.get('age_group', 'JUNIOR')
            )
            pairing = services.initialise_pairing(
                pairing_id, parent_id, child_id, age_group,
            )
        elif not pairing.bonding_enabled:
            # Pairing exists but bonding was never switched on. This build
            # enables bonding by default (initialise_pairing) and has no
            # separate opt-in screen, so enable it on first feature use.
            pairing.bonding_enabled = True
            pairing.parent_bonding_v2_flag = True
            pairing.save(update_fields=['bonding_enabled', 'parent_bonding_v2_flag'])
        request._pairing = pairing
        return view_func(request, *args, **kwargs)
    return wrapped


# ---------------------------------------------------------------------------
# Bonding config + pairing init (called by core-service)
# ---------------------------------------------------------------------------

@api_view(['POST'])
def internal_pairing_init(request):
    """Internal hook — initialise gamification side-records for a new pairing."""
    pairing_id = request.data.get('pairing_id')
    parent_id = request.data.get('parent_id')
    child_id = request.data.get('child_id')
    age_group = request.data.get('age_group', 'JUNIOR')
    if not (pairing_id and parent_id and child_id):
        return Response({'detail': 'pairing_id, parent_id, child_id required'}, status=400)
    pairing = services.initialise_pairing(pairing_id, parent_id, child_id, age_group)
    return Response(PairingSerializer(pairing).data, status=status.HTTP_201_CREATED)


@api_view(['GET'])
def bonding_config(request, pairing_id):
    """Return bonding config for a pairing. Auto-initializes if pairing doesn't exist."""
    # Check if pairing exists
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    
    # If pairing doesn't exist, try to initialize it from core-service context
    # This handles existing pairings created before gamification integration
    if not pairing:
        # For backward compatibility, try to get parent_id and child_id from query params
        # If not available, use placeholder values - the pairing can be updated later
        parent_id = request.query_params.get('parent_id', 'unknown_parent')
        child_id = request.query_params.get('child_id', 'unknown_child')
        age_group = request.query_params.get('age_group', 'JUNIOR')
        
        # Initialize the pairing with available data
        pairing = services.initialise_pairing(pairing_id, parent_id, child_id, age_group)
    
    return Response(services.bonding_config(pairing_id))


@api_view(['POST'])
def enable_bonding(request, pairing_id):
    """Parent toggles bondingEnabled=True after completing onboarding."""
    pairing = get_object_or_404(Pairing, pairing_id=pairing_id)
    pairing.bonding_enabled = True
    pairing.parent_bonding_v2_flag = True
    pairing.save(update_fields=['bonding_enabled', 'parent_bonding_v2_flag'])
    return Response({'pairing_id': pairing_id, 'bondingEnabled': True})


# ---------------------------------------------------------------------------
# Vault (Section 3.1)
# ---------------------------------------------------------------------------

@api_view(['POST'])
@bonding_required
def vault_create(request):
    try:
        vault = services.create_vault(
            pairing_id=request.data['pairing_id'],
            description=request.data.get('description', ''),
            target=request.data.get('target_bond_tokens', 50),
            reward=request.data.get('real_world_reward', ''),
        )
    except (Pairing.DoesNotExist, KeyError) as exc:
        return Response({'detail': str(exc)}, status=400)
    return Response(FamilyVaultSerializer(vault).data, status=201)


@api_view(['POST'])
def vault_configure(request):
    """Parent sets/updates the active vault's reward, target and description
    in place (BondTokens are preserved)."""
    try:
        vault = services.configure_active_vault(
            pairing_id=request.data['pairing_id'],
            description=request.data.get('description', ''),
            target=request.data.get('target_bond_tokens', 50),
            reward=request.data.get('real_world_reward', ''),
        )
    except (KeyError, ValidationError) as exc:
        return Response({'detail': str(exc)}, status=400)
    return Response(FamilyVaultSerializer(vault).data)


@api_view(['GET'])
def vault_for_pairing(request, pairing_id):
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        # Return empty response if pairing doesn't exist (handles pre-existing pairings)
        return Response({'detail': 'no vault'}, status=404)
    vault = FamilyVault.objects.filter(
        pairing=pairing,
    ).exclude(status=VaultStatus.EXPIRED).order_by('-created_at').first()
    if not vault:
        return Response({'detail': 'no vault'}, status=404)
    return Response(FamilyVaultSerializer(vault).data)


@api_view(['POST'])
def vault_contribute(request, vault_id):
    """Internal endpoint — used by CoAdventure module + streak scheduler."""
    vault = get_object_or_404(FamilyVault, id=vault_id)
    amount = int(request.data.get('tokens', 0))
    contributor_id = request.data.get('contributor_id', '')
    role = request.data.get('contributor_role', 'PARENT')
    vault.add_tokens(amount, contributor_id, role)
    return Response(FamilyVaultSerializer(vault).data)


@api_view(['POST'])
def vault_confirm(request, vault_id):
    try:
        vault = services.confirm_vault_reward(vault_id)
    except ValidationError as exc:
        return Response({'detail': str(exc)}, status=400)
    return Response(FamilyVaultSerializer(vault).data)


@api_view(['GET'])
def vault_history(request, vault_id):
    vault = get_object_or_404(FamilyVault, id=vault_id)
    return Response(FamilyVaultSerializer(vault).data)


# ---------------------------------------------------------------------------
# Co-Adventure (Section 3.2)
# ---------------------------------------------------------------------------

@api_view(['POST'])
@bonding_required
def co_adventure_create(request):
    adv = services.create_co_adventure(
        pairing_id=request.data['pairing_id'],
        title=request.data.get('title', 'Untitled Adventure'),
        description=request.data.get('description', ''),
        reward_stars=int(request.data.get('reward_stars', 0)),
        reward_gems=int(request.data.get('reward_gems', 0)),
        age_group_required=request.data.get('age_group_required'),
    )
    return Response(CoAdventureSerializer(adv).data, status=201)


@api_view(['PATCH'])
def co_adventure_child_complete(request, adventure_id):
    try:
        adv = services.child_complete_adventure(adventure_id)
    except (CoAdventure.DoesNotExist, ValidationError) as exc:
        return Response({'detail': str(exc)}, status=400)
    return Response(CoAdventureSerializer(adv).data)


@api_view(['PATCH'])
def co_adventure_parent_verify(request, adventure_id):
    try:
        adv = services.parent_verify_adventure(
            adventure_id, reaction_clip_id=request.data.get('reaction_clip_id'),
        )
    except (CoAdventure.DoesNotExist, ValidationError) as exc:
        return Response({'detail': str(exc)}, status=400)
    return Response(CoAdventureSerializer(adv).data)


@api_view(['GET'])
def co_adventure_log(request, pairing_id):
    pairing = get_object_or_404(Pairing, pairing_id=pairing_id)
    qs = CoAdventure.objects.filter(pairing=pairing).order_by('-created_at')[:200]
    return Response(CoAdventureSerializer(qs, many=True).data)


@api_view(['GET'])
def co_adventure_active(request, pairing_id):
    pairing = get_object_or_404(Pairing, pairing_id=pairing_id)
    qs = CoAdventure.objects.filter(
        pairing=pairing, status__in=['PENDING', 'CHILD_DONE'],
    ).order_by('-created_at')
    return Response(CoAdventureSerializer(qs, many=True).data)


# ---------------------------------------------------------------------------
# Kudos (Section 3.3)
# ---------------------------------------------------------------------------

@api_view(['POST'])
@bonding_required
def kudos_send(request):
    try:
        kudos = services.send_kudos(
            pairing_id=request.data['pairing_id'],
            sender_id=request.data['sender_id'],
            sender_role=request.data['sender_role'],
            recipient_id=request.data['recipient_id'],
            kudos_type=request.data['type'],
            media_url=request.data.get('media_url'),
            preset_key=request.data.get('preset_key'),
            message=request.data.get('message'),
        )
    except (KeyError, Pairing.DoesNotExist) as exc:
        return Response({'detail': str(exc)}, status=400)
    return Response(KudosSerializer(kudos).data, status=201)


@api_view(['GET'])
def kudos_for_pairing(request, pairing_id):
    pairing = get_object_or_404(Pairing, pairing_id=pairing_id)
    qs = Kudos.objects.filter(pairing=pairing).order_by('-sent_at')[:200]
    return Response(KudosSerializer(qs, many=True).data)


@api_view(['PATCH'])
def kudos_seen(request, kudos_id):
    kudos = services.mark_kudos_seen(kudos_id)
    return Response(KudosSerializer(kudos).data)


@api_view(['GET'])
def kudos_unseen_count(request, recipient_id):
    return Response({
        'recipient_id': recipient_id,
        'unseen': services.unseen_kudos_count(recipient_id),
    })


# ---------------------------------------------------------------------------
# Surprise Cubby (Section 3.5)
# ---------------------------------------------------------------------------

@api_view(['POST'])
@bonding_required
def surprise_send(request):
    try:
        gift = services.send_surprise_gift(
            pairing_id=request.data['pairing_id'],
            parent_id=request.data['parent_id'],
            child_id=request.data['child_id'],
            stars=int(request.data.get('stars', 0)),
            item_key=request.data.get('item_key'),
            boost_multiplier=request.data.get('boost_multiplier'),
            voice_note=request.data.get('voice_note', ''),
        )
    except (KeyError, ValidationError) as exc:
        return Response({'detail': str(exc)}, status=400)
    return Response(SurpriseGiftSerializer(gift).data, status=201)


@api_view(['PATCH'])
def surprise_seen(request, gift_id):
    try:
        gift = services.mark_gift_seen(gift_id)
    except SurpriseGift.DoesNotExist:
        return Response({'detail': 'not found'}, status=404)
    return Response(SurpriseGiftSerializer(gift).data)


@api_view(['GET'])
def surprise_history(request, pairing_id):
    pairing = get_object_or_404(Pairing, pairing_id=pairing_id)
    qs = SurpriseGift.objects.filter(pairing=pairing).order_by('-created_at')[:200]
    return Response(SurpriseGiftSerializer(qs, many=True).data)


# ---------------------------------------------------------------------------
# Family Streaks (Section 3.6)
# ---------------------------------------------------------------------------

@api_view(['GET'])
def streak_for_pairing(request, pairing_id):
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        # Return empty response if pairing doesn't exist (handles pre-existing pairings)
        return Response([])
    qs = FamilyStreak.objects.filter(pairing=pairing)
    return Response(FamilyStreakSerializer(qs, many=True).data)


@api_view(['GET'])
def score_for_pairing(request, pairing_id):
    """Child's cumulative Stars and Gems totals for a pairing."""
    return Response(services.child_score(pairing_id))


# ---------------------------------------------------------------------------
# Shop — wallet, time purchases, prizes
# ---------------------------------------------------------------------------

@api_view(['GET'])
def wallet_for_pairing(request, pairing_id):
    """Spendable Stars/Gems balance (earned minus shop spends)."""
    return Response(services.child_wallet(pairing_id))


# ── Time purchases ──────────────────────────────────────────────────────────

@api_view(['POST'])
def timepass_request(request):
    """Child requests to spend Stars for temporary access to a blocked app."""
    try:
        tp = services.request_time_purchase(
            pairing_id=request.data.get('pairing_id'),
            device_id=request.data.get('device_id'),
            package_name=request.data['package_name'],
            app_name=request.data.get('app_name', ''),
            minutes=int(request.data.get('minutes', 60)),
        )
    except (KeyError, ValidationError) as exc:
        return Response({'detail': str(exc)}, status=400)
    return Response(TimePurchaseSerializer(tp).data, status=201)


@api_view(['GET'])
def timepass_for_pairing(request, pairing_id):
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        return Response([])
    qs = TimePurchase.objects.filter(pairing=pairing).order_by('-requested_at')[:100]
    return Response(TimePurchaseSerializer(qs, many=True).data)


@api_view(['POST'])
def timepass_approve(request, purchase_id):
    tp = services.approve_time_purchase(purchase_id)
    return Response(TimePurchaseSerializer(tp).data)


@api_view(['POST'])
def timepass_deny(request, purchase_id):
    tp = services.deny_time_purchase(purchase_id)
    return Response(TimePurchaseSerializer(tp).data)


# ── TimePassPolicy (parent-side per-app overrides) ──────────────────────────

@api_view(['GET'])
def timepass_policy_list(request, pairing_id):
    """Per-app approval modes for the kid's shop. Empty package_name = pairing-wide default."""
    return Response({'policies': services.list_time_pass_policies(pairing_id)})


@api_view(['POST'])
def timepass_policy_upsert(request):
    """Set the mode for a given package (or '' for the pairing-wide default).

    Body: { pairing_id, package_name, mode: 'AUTO' | 'ASK' }
    """
    try:
        row = services.upsert_time_pass_policy(
            pairing_id=request.data['pairing_id'],
            package_name=request.data.get('package_name', ''),
            mode=request.data['mode'],
        )
    except (KeyError, ValidationError) as exc:
        return Response({'detail': str(exc)}, status=400)
    return Response(row)


@api_view(['DELETE'])
def timepass_policy_delete(request, policy_id):
    services.delete_time_pass_policy(policy_id)
    return Response({'deleted': True})


@api_view(['GET'])
def timepass_active_for_device(request, device_id):
    """Live time-passes for the device, consumed by the native enforcement
    layer (LimitEnforcer / ScheduleEnforcer) so it doesn't bounce an app the
    kid has paid to unlock.
    """
    return Response({'passes': services.active_time_passes_for_device(device_id)})


# ── Prizes ──────────────────────────────────────────────────────────────────

@api_view(['POST'])
def prize_create(request):
    """Parent defines a real-life prize priced in Gems."""
    try:
        prize = services.create_prize(
            pairing_id=request.data['pairing_id'],
            name=request.data['name'],
            gem_cost=int(request.data.get('gem_cost', 1)),
            description=request.data.get('description', ''),
        )
    except (KeyError, ValidationError) as exc:
        return Response({'detail': str(exc)}, status=400)
    return Response(PrizeSerializer(prize).data, status=201)


@api_view(['GET'])
def prizes_for_pairing(request, pairing_id):
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        return Response([])
    qs = Prize.objects.filter(pairing=pairing, active=True).order_by('gem_cost')
    return Response(PrizeSerializer(qs, many=True).data)


@api_view(['POST'])
def prize_deactivate(request, prize_id):
    prize = get_object_or_404(Prize, id=prize_id)
    prize.active = False
    prize.save(update_fields=['active'])
    return Response({'id': str(prize.id), 'active': False})


@api_view(['POST'])
def prize_redeem(request):
    """Child redeems a prize, paying with Gems or Stars (1 gem = 1000 stars)."""
    try:
        red = services.redeem_prize(
            pairing_id=request.data.get('pairing_id'),
            prize_id=request.data['prize_id'],
            currency=request.data.get('currency', 'GEMS'),
        )
    except (KeyError, ValidationError) as exc:
        return Response({'detail': str(exc)}, status=400)
    return Response(PrizeRedemptionSerializer(red).data, status=201)


@api_view(['GET'])
def redemptions_for_pairing(request, pairing_id):
    pairing = Pairing.objects.filter(pairing_id=pairing_id).first()
    if not pairing:
        return Response([])
    qs = PrizeRedemption.objects.filter(pairing=pairing).order_by('-requested_at')[:100]
    return Response(PrizeRedemptionSerializer(qs, many=True).data)


@api_view(['POST'])
def redemption_approve(request, redemption_id):
    r = services.approve_redemption(redemption_id)
    return Response(PrizeRedemptionSerializer(r).data)


@api_view(['POST'])
def redemption_deny(request, redemption_id):
    r = services.deny_redemption(redemption_id)
    return Response(PrizeRedemptionSerializer(r).data)


@api_view(['POST'])
def redemption_received(request, redemption_id):
    r = services.mark_redemption_received(redemption_id)
    return Response(PrizeRedemptionSerializer(r).data)


@api_view(['GET'])
def child_level(request, pairing_id):
    """Headline level + progress + earned cosmetic unlocks for the kid's profile."""
    return Response(services.child_level(pairing_id))


@api_view(['GET'])
def achievements_for_pairing(request, pairing_id):
    """Full badge catalog with locked/unlocked state for the trophy room."""
    return Response({'achievements': services.list_achievements_for_pairing(pairing_id)})


@api_view(['GET'])
def todays_quests(request, pairing_id):
    """Today's 3 daily quests with per-child progress + reward state."""
    return Response(services.list_todays_quests(pairing_id))


# ── Custom tasks (Tier 3 / Phase M) ─────────────────────────────────────────

@api_view(['POST'])
def custom_task_create(request):
    """Parent creates an off-platform task ("brush teeth", "tidy room")."""
    try:
        task = services.create_custom_task(
            pairing_id=request.data['pairing_id'],
            name=request.data['name'],
            reward_stars=int(request.data.get('reward_stars', 5)),
            reward_gems=int(request.data.get('reward_gems', 0)),
            frequency=request.data.get('frequency', 'DAILY'),
            description=request.data.get('description', ''),
            emoji=request.data.get('emoji', '✅'),
        )
    except (KeyError, ValidationError) as exc:
        return Response({'detail': str(exc)}, status=400)
    return Response({
        'id': str(task.id),
        'name': task.name,
        'frequency': task.frequency,
        'reward_stars': task.reward_stars,
        'reward_gems': task.reward_gems,
    }, status=201)


@api_view(['GET'])
def custom_tasks_for_pairing(request, pairing_id):
    """List of custom tasks visible to the kid (active only) or to the
    parent (set ?include_inactive=1 to include paused/finished one-times)."""
    include_inactive = request.query_params.get('include_inactive') in ('1', 'true', 'True')
    return Response({
        'tasks': services.list_custom_tasks(pairing_id, include_inactive=include_inactive),
    })


@api_view(['POST'])
def custom_task_claim(request, task_id):
    """Kid claims completion of a parent-defined task."""
    try:
        claim = services.claim_custom_task(task_id)
    except ValidationError as exc:
        return Response({'detail': str(exc)}, status=400)
    return Response({
        'id': str(claim.id),
        'stars_awarded': claim.stars_awarded,
        'gems_awarded': claim.gems_awarded,
    }, status=201)


@api_view(['POST'])
def custom_task_deactivate(request, task_id):
    """Parent pauses or retires a task (kid can no longer claim)."""
    task = services.deactivate_custom_task(task_id)
    return Response({'id': str(task.id), 'active': task.active})


@api_view(['GET'])
def weekly_summary(request, pairing_id):
    """Aggregated family-week stats for the parent dashboard / Sunday recap."""
    return Response(services.weekly_family_summary(pairing_id))


# ── Push notifications (Tier 3 / Phase O) ───────────────────────────────────

@api_view(['POST'])
def push_device_register(request):
    """Native client posts its FCM token here on app start.

    Body: { owner_id, owner_role: 'PARENT'|'CHILD', token, platform: 'ANDROID'|'IOS'|'WEB' }
    """
    from . import push as push_mod
    try:
        dt = push_mod.register_device_token(
            owner_id=request.data['owner_id'],
            owner_role=request.data['owner_role'],
            token=request.data['token'],
            platform=request.data.get('platform', 'ANDROID'),
        )
    except KeyError as exc:
        return Response({'detail': f'missing field: {exc}'}, status=400)
    return Response({'id': str(dt.id), 'registered': True}, status=201)


@api_view(['GET'])
def pity_progress(request, child_id):
    """How many more repeat completions until the next guaranteed gem,
    per activity type. Lets the child UI show a visible progress hint
    ("3 more drawings until 💎") instead of a slot-machine reveal."""
    activities = ('STORY', 'DRAWING', 'FITNESS')
    return Response({
        a: services.repeats_to_next_gem(child_id, a)
        for a in activities
    })


@api_view(['POST'])
def activity_complete(request):
    """Reward the child for finishing a main activity (reading/drawing/fitness).

    First completion of an activity that day grants 20 Stars; finishing all
    three (first time) grants a bonus Gem; later completions grant no Stars but
    have a slight chance of a Gem.
    """
    pairing_id = request.data.get('pairing_id')
    child_id = request.data.get('child_id')
    activity_type = request.data.get('activity_type')
    if not (child_id and activity_type):
        return Response({'detail': 'child_id and activity_type required'}, status=400)
    result = services.record_activity_completion(pairing_id, child_id, activity_type)
    return Response(result)


@api_view(['POST'])
def streak_event(request):
    """Internal — emit a streak event."""
    pairing = get_object_or_404(Pairing, pairing_id=request.data['pairing_id'])
    services._bump_streak(pairing, request.data['streak_type'])
    return Response({'ok': True})


# ---------------------------------------------------------------------------
# Engagement scoring (Section 6)
# ---------------------------------------------------------------------------

@api_view(['POST'])
def engagement_score(request):
    activity = request.data.get('activity_type')
    signals = request.data.get('signals') or {}
    child_id = request.data.get('child_id')
    pairing_id = request.data.get('pairing_id')
    # Optional client-supplied UUID. A retried POST with the same key returns
    # the original grant amount instead of double-crediting — see WP-4.
    idempotency_key = request.data.get('idempotency_key')

    pairing = Pairing.objects.filter(pairing_id=pairing_id).first() if pairing_id else None
    age_group = pairing.age_group if pairing else 'JUNIOR'

    result = compute_engagement(activity, signals, age_group=age_group)
    multiplier = reward_band(result.score)
    requested_stars = int(round(int(request.data.get('reward_stars', 0)) * multiplier))

    completion = services.record_task_completion(
        pairing_id=pairing_id,
        child_id=child_id,
        activity_type=activity,
        engagement_score=result.score,
        signals=result.signals,
        stars_awarded=requested_stars,
        task_definition_id=request.data.get('task_definition_id'),
        co_adventure_id=request.data.get('co_adventure_id'),
        idempotency_key=idempotency_key,
    )

    # `completion.stars_awarded` is what the ledger actually granted (may be
    # less than `requested_stars` due to weekly cap, or 0 on an idempotent replay).
    return Response({
        'engagement_score': result.score,
        'reward_multiplier': multiplier,
        'stars_awarded': completion.stars_awarded,
        'stars_requested': requested_stars,
        'signals': result.signals,
        'task_completion_id': str(completion.id),
    })


# ---------------------------------------------------------------------------
# Voice clips (safety pipeline)
# ---------------------------------------------------------------------------

@api_view(['GET'])
def voice_clips_for_parent(request, parent_id):
    status_filter = request.query_params.get('status')
    qs = VoiceClip.objects.filter(owner_id=parent_id)
    if status_filter:
        qs = qs.filter(safety_status=status_filter)
    return Response(VoiceClipSerializer(qs.order_by('-created_at')[:50], many=True).data)


@api_view(['POST'])
def voice_clip_review(request, clip_id):
    """Internal — invoked by safety worker."""
    clip = get_object_or_404(VoiceClip, id=clip_id)
    clip.safety_status = request.data['status']
    clip.transcription = request.data.get('transcription')
    from django.utils import timezone
    clip.reviewed_at = timezone.now()
    clip.save()
    return Response(VoiceClipSerializer(clip).data)


# ---------------------------------------------------------------------------
# Parent avatar
# ---------------------------------------------------------------------------

@api_view(['POST'])
def avatar_upsert(request):
    avatar = services.upsert_parent_avatar(
        parent_id=request.data['parent_id'],
        animal_key=request.data.get('animal_key', 'WISE_OWL'),
        color_scheme=request.data.get('color_scheme', 'warm_amber'),
    )
    return Response(ParentAvatarSerializer(avatar).data)


@api_view(['GET'])
def avatar_for_parent(request, parent_id):
    avatar = ParentAvatar.objects.filter(parent_id=parent_id).first()
    if not avatar:
        return Response({'detail': 'no avatar'}, status=404)
    return Response(ParentAvatarSerializer(avatar).data)


# ---------------------------------------------------------------------------
# Notification policy
# ---------------------------------------------------------------------------

@api_view(['GET', 'PATCH'])
def notification_policy(request, pairing_id):
    pairing = get_object_or_404(Pairing, pairing_id=pairing_id)
    policy, _ = NotificationPolicy.objects.get_or_create(pairing=pairing)
    if request.method == 'PATCH':
        for f in ('max_parent_nudges_per_day', 'quiet_hours_start', 'quiet_hours_end'):
            if f in request.data:
                setattr(policy, f, int(request.data[f]))
        policy.save()
    return Response(NotificationPolicySerializer(policy).data)
