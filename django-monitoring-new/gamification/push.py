"""Push notification dispatcher (Tier 3 / Phase O).

Single entry point: `send_push(owner_id, title, body, data=None)`.

  * Loads every non-revoked DeviceToken for `owner_id`.
  * If `firebase_admin` is importable AND a service-account JSON path is
    set via FCM_CREDENTIALS env var, sends a real push.
  * Otherwise logs the would-be payload at INFO level so the dev/demo
    flow still demonstrates the call without forcing FCM credentials.

When FCM returns InvalidRegistration / NotRegistered for a token, the
DeviceToken row is marked revoked so the next pass skips it.

Tests can monkey-patch `_fcm_send_one` to assert dispatch was attempted.
"""

from __future__ import annotations

import logging
import os
from typing import Iterable, Optional

from django.utils import timezone

from .models import DeviceToken

log = logging.getLogger('gamification.push')

# Lazy-imported so a dev environment without firebase-admin still boots.
_fcm_app = None
_fcm_messaging = None
_fcm_init_attempted = False


def _maybe_init_fcm():
    """Try to import + initialise firebase-admin. Safe to call repeatedly."""
    global _fcm_app, _fcm_messaging, _fcm_init_attempted
    if _fcm_init_attempted:
        return _fcm_app is not None
    _fcm_init_attempted = True
    creds_path = os.environ.get('FCM_CREDENTIALS', '')
    if not creds_path or not os.path.exists(creds_path):
        log.info('FCM disabled — FCM_CREDENTIALS unset or file missing.')
        return False
    try:
        import firebase_admin
        from firebase_admin import credentials, messaging
    except ImportError:
        log.info('FCM disabled — firebase_admin not installed.')
        return False
    try:
        if not firebase_admin._apps:
            _fcm_app = firebase_admin.initialize_app(
                credentials.Certificate(creds_path),
            )
        else:
            _fcm_app = firebase_admin.get_app()
        _fcm_messaging = messaging
        log.info('FCM initialised from %s', creds_path)
        return True
    except Exception as exc:
        log.warning('FCM init failed: %s', exc)
        return False


def _fcm_send_one(token: str, title: str, body: str, data: Optional[dict]) -> str:
    """Send one push via FCM. Returns 'ok' / 'invalid_token' / 'error'."""
    if not _maybe_init_fcm():
        return 'fcm_disabled'
    try:
        message = _fcm_messaging.Message(
            token=token,
            notification=_fcm_messaging.Notification(title=title, body=body),
            data={k: str(v) for k, v in (data or {}).items()},
        )
        _fcm_messaging.send(message)
        return 'ok'
    except Exception as exc:
        msg = str(exc).lower()
        if 'invalidregistration' in msg or 'notregistered' in msg or 'unregistered' in msg:
            return 'invalid_token'
        log.warning('FCM send error: %s', exc)
        return 'error'


def send_push(
    owner_id: str,
    title: str,
    body: str,
    data: Optional[dict] = None,
) -> dict:
    """Dispatch a push to every active device of `owner_id`.

    Returns a dispatch report:
      { 'tokens': N, 'sent': N, 'invalid': N, 'errors': N, 'mode': 'fcm' | 'log' }
    """
    tokens = list(
        DeviceToken.objects
        .filter(owner_id=owner_id, revoked_at__isnull=True)
    )
    if not tokens:
        log.info('send_push: no devices for owner=%s — payload=%r', owner_id, title)
        return {'tokens': 0, 'sent': 0, 'invalid': 0, 'errors': 0, 'mode': 'noop'}

    have_fcm = _maybe_init_fcm()
    sent = invalid = errors = 0
    for dt in tokens:
        if not have_fcm:
            # Stub mode: log the payload + count as "sent" for callers.
            log.info(
                'push[stub] owner=%s platform=%s title=%r body=%r data=%r',
                owner_id, dt.platform, title, body, data,
            )
            sent += 1
            continue
        result = _fcm_send_one(dt.token, title, body, data)
        if result == 'ok':
            sent += 1
        elif result == 'invalid_token':
            dt.revoked_at = timezone.now()
            dt.save(update_fields=['revoked_at'])
            invalid += 1
        else:
            errors += 1
    return {
        'tokens': len(tokens),
        'sent': sent,
        'invalid': invalid,
        'errors': errors,
        'mode': 'fcm' if have_fcm else 'log',
    }


def register_device_token(
    owner_id: str, owner_role: str, token: str, platform: str = 'ANDROID',
) -> DeviceToken:
    """Upsert a device token — same token re-registering refreshes ownership
    and clears any revoked_at (the kid uninstalled then reinstalled)."""
    dt, _ = DeviceToken.objects.update_or_create(
        token=token,
        defaults={
            'owner_id': owner_id,
            'owner_role': owner_role,
            'platform': platform,
            'revoked_at': None,
        },
    )
    return dt
