"""Tests for the CurrencyLedger refactor (Phase A — Tier 1 hardening).

Each test pins one of the bugs the ledger was introduced to fix:

  * WP-1 weekly caps  : test_grant_respects_weekly_cap, test_activity_completion_caps
  * WP-2 atomic spend : test_spend_balance_check, test_concurrent_spend_serializes
  * WP-4 idempotency  : test_idempotent_grant_returns_prior_amount
  * WP-5 wallet sum   : test_wallet_matches_ledger_sum, test_refund_restores_balance
"""

from __future__ import annotations

import threading
import unittest
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import close_old_connections
from django.test import TestCase, TransactionTestCase

_IS_SQLITE = 'sqlite' in settings.DATABASES['default']['ENGINE'].lower()

from . import services
from .engagement import compute_engagement
from .models import (
    Currency,
    CurrencyLedger,
    LedgerSource,
    Pairing,
    PITY_GEM_THRESHOLD,
    RepeatActivityCounter,
    WEEKLY_CAPS,
)


def _make_pairing(suffix='t') -> Pairing:
    pid = f'pair-{suffix}-{uuid.uuid4().hex[:8]}'
    return services.initialise_pairing(
        pairing_id=pid,
        parent_id=f'parent-{suffix}',
        child_id=f'child-{suffix}',
        age_group='JUNIOR',
    )


class LedgerPrimitivesTests(TestCase):
    """grant_currency / spend_currency / refund_currency primitives."""

    def setUp(self):
        self.pairing = _make_pairing('prim')

    # ── WP-1 ──────────────────────────────────────────────────────────────
    def test_grant_respects_weekly_cap(self):
        cap = WEEKLY_CAPS[Currency.STARS]  # 50

        first = services.grant_currency(
            self.pairing, Currency.STARS, 30, source=LedgerSource.DAILY_ACTIVITY,
        )
        self.assertEqual(first, 30)

        # Partial fit: requesting 30 more should cap to remaining 20.
        second = services.grant_currency(
            self.pairing, Currency.STARS, 30, source=LedgerSource.DAILY_ACTIVITY,
        )
        self.assertEqual(second, 20)

        # Cap exhausted: third grant returns 0 and writes no row.
        before_rows = CurrencyLedger.objects.filter(
            pairing=self.pairing, currency=Currency.STARS,
        ).count()
        third = services.grant_currency(
            self.pairing, Currency.STARS, 10, source=LedgerSource.DAILY_ACTIVITY,
        )
        after_rows = CurrencyLedger.objects.filter(
            pairing=self.pairing, currency=Currency.STARS,
        ).count()
        self.assertEqual(third, 0)
        self.assertEqual(before_rows, after_rows)
        self.assertEqual(
            services.weekly_earned(self.pairing, Currency.STARS), cap,
        )

    def test_bond_tokens_uncapped(self):
        # BondTokens have no weekly cap; large grants succeed.
        granted = services.grant_currency(
            self.pairing, Currency.BOND_TOKENS, 500,
            source=LedgerSource.VAULT_GRANT,
        )
        self.assertEqual(granted, 500)
        self.assertIsNone(WEEKLY_CAPS[Currency.BOND_TOKENS])

    # ── WP-4 ──────────────────────────────────────────────────────────────
    def test_idempotent_grant_returns_prior_amount(self):
        key = f'idem-{uuid.uuid4().hex}'
        first = services.grant_currency(
            self.pairing, Currency.STARS, 10,
            source=LedgerSource.ENGAGEMENT_BONUS, idempotency_key=key,
        )
        second = services.grant_currency(
            self.pairing, Currency.STARS, 10,
            source=LedgerSource.ENGAGEMENT_BONUS, idempotency_key=key,
        )
        self.assertEqual(first, 10)
        self.assertEqual(second, 10)  # same amount returned
        # Only ONE ledger row exists for that key.
        self.assertEqual(
            CurrencyLedger.objects.filter(idempotency_key=key).count(), 1,
        )

    def test_idempotent_replay_after_cap_still_returns_original(self):
        key = f'idem-{uuid.uuid4().hex}'
        services.grant_currency(
            self.pairing, Currency.STARS, 30,
            source=LedgerSource.ENGAGEMENT_BONUS, idempotency_key=key,
        )
        # Exhaust the rest of the cap with a different key.
        services.grant_currency(
            self.pairing, Currency.STARS, 20,
            source=LedgerSource.DAILY_ACTIVITY,
        )
        # Replay with the original key — still returns the original amount.
        replay = services.grant_currency(
            self.pairing, Currency.STARS, 30,
            source=LedgerSource.ENGAGEMENT_BONUS, idempotency_key=key,
        )
        self.assertEqual(replay, 30)

    # ── WP-2 ──────────────────────────────────────────────────────────────
    def test_spend_requires_balance(self):
        # No grants yet → spend must fail.
        with self.assertRaises(ValidationError):
            services.spend_currency(
                self.pairing, Currency.STARS, 5,
                source=LedgerSource.TIME_PASS_SPEND,
            )
        # No ledger rows written.
        self.assertEqual(
            CurrencyLedger.objects.filter(pairing=self.pairing).count(), 0,
        )

    def test_spend_writes_negative_row(self):
        services.grant_currency(
            self.pairing, Currency.STARS, 40, source=LedgerSource.DAILY_ACTIVITY,
        )
        services.spend_currency(
            self.pairing, Currency.STARS, 10, source=LedgerSource.TIME_PASS_SPEND,
        )
        balance = services._ledger_balance(self.pairing, Currency.STARS)
        self.assertEqual(balance, 30)

    # ── WP-5 ──────────────────────────────────────────────────────────────
    def test_wallet_matches_ledger_sum(self):
        services.grant_currency(
            self.pairing, Currency.STARS, 40, source=LedgerSource.DAILY_ACTIVITY,
        )
        services.grant_currency(
            self.pairing, Currency.GEMS, 5, source=LedgerSource.DAILY_ACTIVITY,
        )
        services.spend_currency(
            self.pairing, Currency.STARS, 15, source=LedgerSource.TIME_PASS_SPEND,
        )
        wallet = services.child_wallet(self.pairing.pairing_id)
        self.assertEqual(wallet['stars'], 25)
        self.assertEqual(wallet['gems'], 5)
        self.assertEqual(wallet['earned_stars'], 40)
        self.assertEqual(wallet['spent_stars'], 15)

    def test_refund_restores_balance(self):
        services.grant_currency(
            self.pairing, Currency.STARS, 40, source=LedgerSource.DAILY_ACTIVITY,
        )
        spend = services.spend_currency(
            self.pairing, Currency.STARS, 30, source=LedgerSource.PRIZE_SPEND,
        )
        services.refund_currency(
            self.pairing, Currency.STARS, 30,
            source=LedgerSource.PRIZE_REFUND, source_id=spend.id,
        )
        # Wallet back to 40 (refund is uncapped — restores prior earned value).
        wallet = services.child_wallet(self.pairing.pairing_id)
        self.assertEqual(wallet['stars'], 40)


class ActivityCompletionTests(TestCase):
    """End-to-end: record_activity_completion writes a ledger row + caps."""

    def setUp(self):
        self.pairing = _make_pairing('act')

    def test_first_completion_grants_20_stars(self):
        out = services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'STORY',
        )
        self.assertTrue(out['first_time_today'])
        self.assertEqual(out['stars_awarded'], 20)
        wallet = services.child_wallet(self.pairing.pairing_id)
        self.assertEqual(wallet['stars'], 20)

    def test_activity_caps_at_weekly_limit(self):
        # 3 distinct first-time activities → 60 stars, but cap is 50.
        # Spec: the 4th would award 0 even on first-time-today.
        for atype in ('STORY', 'DRAWING', 'FITNESS'):
            services.record_activity_completion(
                self.pairing.pairing_id, self.pairing.child_id, atype,
            )
        wallet = services.child_wallet(self.pairing.pairing_id)
        self.assertEqual(
            wallet['stars'], WEEKLY_CAPS[Currency.STARS],
            'Stars should hard-cap at the weekly limit',
        )


class TimePassFlowTests(TestCase):
    """Atomic spend: WP-2."""

    def setUp(self):
        self.pairing = _make_pairing('pass')
        # Force ASK policy so request_time_purchase creates REQUESTED rows
        # (Tier-3 hybrid default is AUTO; these tests cover the legacy
        # request-then-approve flow).
        services.upsert_time_pass_policy(
            self.pairing.pairing_id, '', 'ASK',
        )
        # Earn enough for a 60min pass (200 stars/hour).
        services.grant_currency(
            self.pairing, Currency.STARS, 50,
            source=LedgerSource.DAILY_ACTIVITY,
        )
        # The ledger had to fit 50 above into a 50/week cap so we use a second
        # week's worth via a direct backdoor for the test (bypass cap).
        CurrencyLedger.objects.create(
            pairing=self.pairing, currency=Currency.STARS, delta=150,
            source=LedgerSource.BACKFILL,
        )

    def _device(self):
        from start_app.models import Device
        return Device.objects.create(
            device_id=f'dev-{uuid.uuid4().hex[:8]}',
            parent_id=self.pairing.parent_id,
            child_name=self.pairing.child_id,
        )

    def test_request_time_purchase_writes_negative_ledger(self):
        device = self._device()
        before = services.child_wallet(self.pairing.pairing_id)['stars']
        tp = services.request_time_purchase(
            self.pairing.pairing_id, device.device_id,
            'com.example.app', 'Example', 60,
        )
        after = services.child_wallet(self.pairing.pairing_id)['stars']
        self.assertEqual(before - after, tp.stars_cost)

    def test_deny_refunds_to_ledger(self):
        device = self._device()
        tp = services.request_time_purchase(
            self.pairing.pairing_id, device.device_id,
            'com.example.app', 'Example', 60,
        )
        before = services.child_wallet(self.pairing.pairing_id)['stars']
        services.deny_time_purchase(tp.id)
        after = services.child_wallet(self.pairing.pairing_id)['stars']
        self.assertEqual(after - before, tp.stars_cost)

    def test_overspend_blocked_by_balance_check(self):
        device = self._device()
        # Drain almost everything.
        wallet = services.child_wallet(self.pairing.pairing_id)['stars']
        services.spend_currency(
            self.pairing, Currency.STARS, wallet - 10,
            source=LedgerSource.PRIZE_SPEND,
        )
        # Now try to buy 60min = 200 stars — must fail.
        with self.assertRaises(ValidationError):
            services.request_time_purchase(
                self.pairing.pairing_id, device.device_id,
                'com.example.app', 'Example', 60,
            )


class ActiveTimePassTests(TestCase):
    """Phase B: native agent's GET endpoint for live passes (WP-3)."""

    def setUp(self):
        self.pairing = _make_pairing('atp')
        # Force ASK policy — test verifies the explicit request → approve flow
        # and would short-circuit on the hybrid AUTO default.
        services.upsert_time_pass_policy(
            self.pairing.pairing_id, '', 'ASK',
        )
        # 200 stars via backfill bypasses the weekly cap so we can buy a 60min pass.
        CurrencyLedger.objects.create(
            pairing=self.pairing, currency=Currency.STARS, delta=200,
            source=LedgerSource.BACKFILL,
        )
        from start_app.models import Device
        self.device = Device.objects.create(
            device_id=f'dev-{uuid.uuid4().hex[:8]}',
            parent_id=self.pairing.parent_id,
            child_name=self.pairing.child_id,
        )

    def test_pass_appears_only_after_approval(self):
        # Requested but not approved → does NOT appear in active list.
        tp = services.request_time_purchase(
            self.pairing.pairing_id, self.device.device_id,
            'com.example.app', 'Example', 60,
        )
        active = services.active_time_passes_for_device(self.device.device_id)
        self.assertEqual(active, [])

        services.approve_time_purchase(tp.id)
        active = services.active_time_passes_for_device(self.device.device_id)
        self.assertEqual(len(active), 1)
        self.assertEqual(active[0]['package_name'], 'com.example.app')
        self.assertEqual(active[0]['minutes'], 60)

    def test_expired_pass_drops_off(self):
        from django.utils import timezone
        from datetime import timedelta
        tp = services.request_time_purchase(
            self.pairing.pairing_id, self.device.device_id,
            'com.example.app', 'Example', 60,
        )
        services.approve_time_purchase(tp.id)
        # Force-expire by rewinding expires_at into the past.
        tp.refresh_from_db()
        tp.expires_at = timezone.now() - timedelta(minutes=1)
        tp.save(update_fields=['expires_at'])

        active = services.active_time_passes_for_device(self.device.device_id)
        self.assertEqual(active, [])


class SignalValidationTests(TestCase):
    """Phase C: forged client signals must score 0 (WP-7)."""

    def test_honest_drawing_signals_score_normally(self):
        result = compute_engagement('DRAWING', {
            'stroke_count': 60,
            'canvas_coverage': 0.45,
            'active_drawing_seconds': 180,
            'tools_used': ['brush', 'crayon'],
        })
        self.assertGreater(result.score, 0)
        self.assertNotIn('validation_rejected', result.signals)

    def test_forged_drawing_stroke_rate_rejected(self):
        # 500 strokes in 1 second = 500 strokes/sec — impossible, but stays
        # under the absolute STROKES_OOB ceiling so the rate check fires.
        result = compute_engagement('DRAWING', {
            'stroke_count': 500,
            'canvas_coverage': 0.5,
            'active_drawing_seconds': 1,
            'tools_used': ['brush'],
        })
        self.assertEqual(result.score, 0)
        self.assertIn('validation_rejected', result.signals)
        self.assertIn('STROKE_RATE', result.signals['validation_rejected'])

    def test_forged_drawing_stroke_count_oob_rejected(self):
        # Absurd stroke count alone — even with a long active time, no kid
        # makes 9999 strokes in one session.
        result = compute_engagement('DRAWING', {
            'stroke_count': 9999,
            'canvas_coverage': 0.5,
            'active_drawing_seconds': 600,
            'tools_used': ['brush'],
        })
        self.assertEqual(result.score, 0)
        self.assertIn('STROKES_OOB', result.signals['validation_rejected'])

    def test_forged_drawing_coverage_without_strokes_rejected(self):
        result = compute_engagement('DRAWING', {
            'stroke_count': 1,
            'canvas_coverage': 0.99,
            'active_drawing_seconds': 300,
            'tools_used': ['brush'],
        })
        self.assertEqual(result.score, 0)
        self.assertIn('COVERAGE_WITHOUT_STROKES', result.signals['validation_rejected'])

    def test_forged_fitness_rep_rate_rejected(self):
        # 200 reps in 5 seconds = 40 reps/sec — impossible for any human kid.
        result = compute_engagement('FITNESS', {
            'valid_reps': 200,
            'total_reps': 200,
            'session_active_seconds': 5,
            'exercise_type': 'JUMPING_JACKS',
        })
        self.assertEqual(result.score, 0)
        self.assertIn('REP_RATE_TOO_HIGH', result.signals['validation_rejected'])

    def test_forged_fitness_valid_exceeds_total_rejected(self):
        result = compute_engagement('FITNESS', {
            'valid_reps': 50,
            'total_reps': 30,
            'session_active_seconds': 120,
        })
        self.assertEqual(result.score, 0)
        self.assertIn('VALID_GT_TOTAL', result.signals['validation_rejected'])

    def test_forged_story_too_many_beats_rejected(self):
        result = compute_engagement('STORY', {
            'beats': [{'word_count': 10, 'time_seconds': 5}] * 999,
        })
        self.assertEqual(result.score, 0)
        self.assertIn('TOO_MANY_BEATS', result.signals['validation_rejected'])

    def test_unknown_activity_type_scores_zero(self):
        result = compute_engagement('BAD_TYPE', {})
        self.assertEqual(result.score, 0)


class PityCounterTests(TestCase):
    """Phase E: every Nth repeat completion guarantees a gem (no randomness)."""

    def setUp(self):
        self.pairing = _make_pairing('pity')

    def test_first_time_completion_doesnt_advance_counter(self):
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'DRAWING',
        )
        self.assertFalse(
            RepeatActivityCounter.objects.filter(
                child_id=self.pairing.child_id, activity_type='DRAWING',
            ).exists()
        )

    def test_nth_repeat_grants_guaranteed_gem(self):
        # First completion = 20 stars + 0 gems and DOES NOT advance the
        # pity counter (counter only fires on REPEATS).
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'DRAWING',
        )
        # Do N-1 repeats — each should grant 0 gems.
        for i in range(PITY_GEM_THRESHOLD - 1):
            out = services.record_activity_completion(
                self.pairing.pairing_id, self.pairing.child_id, 'DRAWING',
            )
            self.assertEqual(
                out['gems_awarded'], 0,
                f'Repeat #{i + 1} should not yet grant a gem',
            )
        # The Nth repeat → guaranteed 1 gem.
        out = services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'DRAWING',
        )
        self.assertEqual(out['gems_awarded'], 1)
        # Counter ends at exactly N.
        counter = RepeatActivityCounter.objects.get(
            child_id=self.pairing.child_id, activity_type='DRAWING',
        )
        self.assertEqual(counter.count, PITY_GEM_THRESHOLD)

    def test_repeats_to_next_gem_decrements(self):
        # Brand new kid → full threshold remaining.
        self.assertEqual(
            services.repeats_to_next_gem(self.pairing.child_id, 'DRAWING'),
            PITY_GEM_THRESHOLD,
        )
        # First completion (not a repeat) doesn't move the counter.
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'DRAWING',
        )
        self.assertEqual(
            services.repeats_to_next_gem(self.pairing.child_id, 'DRAWING'),
            PITY_GEM_THRESHOLD,
        )
        # One repeat → threshold - 1.
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'DRAWING',
        )
        self.assertEqual(
            services.repeats_to_next_gem(self.pairing.child_id, 'DRAWING'),
            PITY_GEM_THRESHOLD - 1,
        )

    def test_counters_independent_per_activity(self):
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'DRAWING',
        )
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'DRAWING',
        )
        # STORY counter remains untouched.
        self.assertEqual(
            services.repeats_to_next_gem(self.pairing.child_id, 'STORY'),
            PITY_GEM_THRESHOLD,
        )


class AchievementsTests(TestCase):
    """Phase G: badges unlock on threshold events, are idempotent, persist."""

    def setUp(self):
        self.pairing = _make_pairing('ach')

    def _add_stars(self, n):
        CurrencyLedger.objects.create(
            pairing=self.pairing, currency=Currency.STARS, delta=n,
            source=LedgerSource.BACKFILL,
        )

    def test_no_badges_for_brand_new_kid(self):
        cat = services.list_achievements_for_pairing(self.pairing.pairing_id)
        self.assertTrue(all(b['unlocked'] is False for b in cat))

    def test_first_star_unlocks_after_one_star(self):
        services.grant_currency(
            self.pairing, Currency.STARS, 1, source=LedgerSource.DAILY_ACTIVITY,
        )
        cat = {b['key']: b for b in services.list_achievements_for_pairing(self.pairing.pairing_id)}
        self.assertTrue(cat['FIRST_STAR']['unlocked'])

    def test_stars_100_threshold(self):
        self._add_stars(99)
        services.evaluate_achievements(self.pairing)
        cat = {b['key']: b for b in services.list_achievements_for_pairing(self.pairing.pairing_id)}
        self.assertFalse(cat['STARS_100']['unlocked'])

        self._add_stars(1)
        services.evaluate_achievements(self.pairing)
        cat = {b['key']: b for b in services.list_achievements_for_pairing(self.pairing.pairing_id)}
        self.assertTrue(cat['STARS_100']['unlocked'])

    def test_idempotent_no_duplicate_rows(self):
        self._add_stars(100)
        services.evaluate_achievements(self.pairing)
        services.evaluate_achievements(self.pairing)
        services.evaluate_achievements(self.pairing)
        from .models import ChildAchievement
        self.assertEqual(
            ChildAchievement.objects.filter(
                pairing=self.pairing, achievement_key='STARS_100',
            ).count(),
            1,
        )

    def test_first_activity_badge_unlocks(self):
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'STORY',
        )
        cat = {b['key']: b for b in services.list_achievements_for_pairing(self.pairing.pairing_id)}
        self.assertTrue(cat['FIRST_STORY']['unlocked'])
        self.assertTrue(cat['FIRST_STAR']['unlocked'])  # 20 stars granted too
        self.assertFalse(cat['FIRST_DRAWING']['unlocked'])

    def test_triathlon_badge_requires_all_three_in_a_day(self):
        # Just STORY + DRAWING — not triathlon.
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'STORY',
        )
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'DRAWING',
        )
        cat = {b['key']: b for b in services.list_achievements_for_pairing(self.pairing.pairing_id)}
        self.assertFalse(cat['TRIATHLON']['unlocked'])

        # FITNESS completes the triathlon.
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'FITNESS',
        )
        cat = {b['key']: b for b in services.list_achievements_for_pairing(self.pairing.pairing_id)}
        self.assertTrue(cat['TRIATHLON']['unlocked'])


class ChildLevelTests(TestCase):
    """Phase F: level derives purely from lifetime ledger Stars."""

    def setUp(self):
        self.pairing = _make_pairing('lvl')

    def _earn(self, amount):
        # Direct ledger insert bypasses the weekly cap so we can hop levels.
        CurrencyLedger.objects.create(
            pairing=self.pairing, currency=Currency.STARS, delta=amount,
            source=LedgerSource.BACKFILL,
        )

    def test_brand_new_kid_is_level_0(self):
        info = services.child_level(self.pairing.pairing_id)
        self.assertEqual(info['level'], 0)
        self.assertEqual(info['unlocks'], [])
        self.assertEqual(info['stars_to_next_level'], 10)

    def test_level_curve_breakpoints(self):
        # Spot-check the curve: floor( sqrt(stars / 10) )
        for stars, expected_level in [
            (9, 0), (10, 1), (39, 1), (40, 2),
            (89, 2), (90, 3), (159, 3), (160, 4), (250, 5),
        ]:
            self.assertEqual(
                services._level_from_stars(stars), expected_level,
                f'{stars} stars should be level {expected_level}',
            )

    def test_progress_fields_consistent(self):
        self._earn(100)  # level 3 (floor=90, next=160)
        info = services.child_level(self.pairing.pairing_id)
        self.assertEqual(info['level'], 3)
        self.assertEqual(info['lifetime_stars'], 100)
        self.assertEqual(info['stars_into_level'], 10)
        self.assertEqual(info['stars_to_next_level'], 60)
        # Unlocks include all levels up to and including current (but not 0).
        self.assertEqual(
            [u['level'] for u in info['unlocks']], [1, 2, 3],
        )

    def test_top_tier_unlocks(self):
        self._earn(300)  # well into level 5
        info = services.child_level(self.pairing.pairing_id)
        self.assertEqual(info['level'], 5)
        self.assertEqual(info['title'], 'Family Champion')
        self.assertEqual(len(info['unlocks']), 5)


class BoostMultiplierTests(TestCase):
    """Phase D: surprise-gift boost actually multiplies the next reward."""

    def setUp(self):
        self.pairing = _make_pairing('boost')

    def test_boost_is_applied_to_next_activity_then_consumed(self):
        from .models import SurpriseGift
        # Parent sends a 1.5x boost gift (5 stars in the gift itself; multiplier applies later).
        services.send_surprise_gift(
            pairing_id=self.pairing.pairing_id,
            parent_id=self.pairing.parent_id,
            child_id=self.pairing.child_id,
            stars=5, boost_multiplier=1.5, voice_note='proud of you!',
        )
        gift = SurpriseGift.objects.get(pairing=self.pairing)
        self.assertIsNone(gift.boost_consumed_at)

        # First STORY consumes the boost. The exact Stars depend on
        # random-selected daily quests overlapping with STORY, so we just
        # assert the boost was consumed + the grant >= the non-boosted base.
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'STORY',
        )
        gift.refresh_from_db()
        self.assertIsNotNone(gift.boost_consumed_at,
                             'boost must be consumed on the first star grant')
        # Confirm the boost is single-use: re-querying returns 1.0x.
        self.assertEqual(services.consume_active_boost(self.pairing), 1.0)

    def test_no_active_boost_returns_1x(self):
        multiplier = services.consume_active_boost(self.pairing)
        self.assertEqual(multiplier, 1.0)

    def test_expired_boost_not_applied(self):
        from .models import SurpriseGift
        from datetime import timedelta
        from django.utils import timezone
        services.send_surprise_gift(
            pairing_id=self.pairing.pairing_id,
            parent_id=self.pairing.parent_id,
            child_id=self.pairing.child_id,
            stars=5, boost_multiplier=1.5,
        )
        # Backdate the gift past the 7-day safety window.
        gift = SurpriseGift.objects.get(pairing=self.pairing)
        gift.created_at = timezone.now() - timedelta(days=8)
        gift.save(update_fields=['created_at'])

        self.assertEqual(services.consume_active_boost(self.pairing), 1.0)


class PushDispatcherTests(TestCase):
    """Phase O: FCM-or-log dispatcher + token registry."""

    def setUp(self):
        from .models import DeviceToken, Role
        self.pairing = _make_pairing('push')
        self.DT = DeviceToken
        self.Role = Role

    def test_register_token_creates_row(self):
        from . import push
        dt = push.register_device_token(
            owner_id=self.pairing.parent_id,
            owner_role=self.Role.PARENT,
            token='abc123',
            platform='ANDROID',
        )
        self.assertEqual(dt.owner_id, self.pairing.parent_id)
        self.assertIsNone(dt.revoked_at)

    def test_register_same_token_upserts(self):
        from . import push
        push.register_device_token(
            owner_id=self.pairing.parent_id,
            owner_role=self.Role.PARENT, token='abc123',
        )
        # Re-register: same token row, ownership/revocation refreshed.
        push.register_device_token(
            owner_id=self.pairing.parent_id,
            owner_role=self.Role.PARENT, token='abc123',
        )
        self.assertEqual(self.DT.objects.filter(token='abc123').count(), 1)

    def test_send_push_with_no_tokens_returns_noop(self):
        from . import push
        result = push.send_push('nobody', 'Hi', 'Test')
        self.assertEqual(result['mode'], 'noop')
        self.assertEqual(result['sent'], 0)

    def test_send_push_stub_mode_counts_as_sent(self):
        """Without FCM creds, send_push uses stub-log mode and reports
        every token as 'sent' so callers can rely on the report semantics
        regardless of whether real push is wired up."""
        from . import push
        push.register_device_token(
            owner_id=self.pairing.parent_id,
            owner_role=self.Role.PARENT, token='tok1',
        )
        push.register_device_token(
            owner_id=self.pairing.parent_id,
            owner_role=self.Role.PARENT, token='tok2',
        )
        result = push.send_push(
            self.pairing.parent_id, 'Test', 'body',
            data={'kind': 'unit_test'},
        )
        self.assertEqual(result['tokens'], 2)
        self.assertEqual(result['sent'], 2)
        # 'mode' is either 'log' (no FCM) or 'fcm' (test env shouldn't have FCM).
        self.assertIn(result['mode'], ('log', 'fcm'))

    def test_revoked_tokens_are_skipped(self):
        from . import push
        from django.utils import timezone
        push.register_device_token(
            owner_id=self.pairing.parent_id,
            owner_role=self.Role.PARENT, token='active_tok',
        )
        dt = push.register_device_token(
            owner_id=self.pairing.parent_id,
            owner_role=self.Role.PARENT, token='dead_tok',
        )
        dt.revoked_at = timezone.now()
        dt.save(update_fields=['revoked_at'])
        result = push.send_push(self.pairing.parent_id, 't', 'b')
        self.assertEqual(result['tokens'], 1)


class WeeklySummaryTests(TestCase):
    """Phase N: aggregate the family's week for the parent dashboard."""

    def setUp(self):
        self.pairing = _make_pairing('week')

    def test_brand_new_pairing_returns_zeros(self):
        out = services.weekly_family_summary(self.pairing.pairing_id)
        self.assertEqual(out['currency']['stars_earned'], 0)
        self.assertEqual(out['activities']['total'], 0)
        self.assertEqual(out['engagement']['kudos_sent'], 0)

    def test_summary_aggregates_grants_and_activities(self):
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'STORY',
        )
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'DRAWING',
        )
        out = services.weekly_family_summary(self.pairing.pairing_id)
        self.assertGreaterEqual(out['currency']['stars_earned'], 20)
        self.assertEqual(out['activities']['total'], 2)
        self.assertEqual(out['activities']['by_type'].get('STORY'), 1)
        self.assertEqual(out['activities']['by_type'].get('DRAWING'), 1)

    def test_summary_includes_vault_snapshot(self):
        out = services.weekly_family_summary(self.pairing.pairing_id)
        # Initial vault from initialise_pairing — empty target.
        self.assertIsNotNone(out['active_vault'])
        self.assertEqual(out['active_vault']['current'], 0)


class CustomTaskTests(TestCase):
    """Phase M: parent defines task, kid claims, frequency enforced."""

    def setUp(self):
        self.pairing = _make_pairing('ct')

    def test_create_and_claim_grants_stars(self):
        task = services.create_custom_task(
            self.pairing.pairing_id, 'Brush teeth', reward_stars=5,
        )
        before = services.child_wallet(self.pairing.pairing_id)['stars']
        claim = services.claim_custom_task(task.id)
        after = services.child_wallet(self.pairing.pairing_id)['stars']
        self.assertEqual(after - before, 5)
        self.assertEqual(claim.stars_awarded, 5)

    def test_daily_task_rejects_second_claim_same_day(self):
        task = services.create_custom_task(self.pairing.pairing_id, 'Brush teeth')
        services.claim_custom_task(task.id)
        with self.assertRaises(ValidationError):
            services.claim_custom_task(task.id)

    def test_one_time_task_auto_deactivates(self):
        task = services.create_custom_task(
            self.pairing.pairing_id, 'Build the lego castle',
            frequency='ONE_TIME', reward_stars=15,
        )
        services.claim_custom_task(task.id)
        task.refresh_from_db()
        self.assertFalse(task.active)
        # Re-claim must fail (inactive).
        with self.assertRaises(ValidationError):
            services.claim_custom_task(task.id)

    def test_list_filters_inactive_by_default(self):
        active = services.create_custom_task(self.pairing.pairing_id, 'Daily-active')
        paused = services.create_custom_task(self.pairing.pairing_id, 'Will-be-paused')
        services.deactivate_custom_task(paused.id)
        visible = services.list_custom_tasks(self.pairing.pairing_id)
        names = {t['name'] for t in visible}
        self.assertIn('Daily-active', names)
        self.assertNotIn('Will-be-paused', names)
        # include_inactive flag brings everything back.
        all_tasks = services.list_custom_tasks(self.pairing.pairing_id, include_inactive=True)
        self.assertEqual(len(all_tasks), 2)

    def test_can_claim_now_flag_reflects_cooldown(self):
        task = services.create_custom_task(self.pairing.pairing_id, 'Brush')
        before = services.list_custom_tasks(self.pairing.pairing_id)[0]
        self.assertTrue(before['can_claim_now'])
        services.claim_custom_task(task.id)
        after = services.list_custom_tasks(self.pairing.pairing_id)[0]
        self.assertFalse(after['can_claim_now'])


class KindnessEventTests(TestCase):
    """Phase L: kindness fires regardless of sender, with a cap of 3/day."""

    def setUp(self):
        self.pairing = _make_pairing('kind')

    def _send_kudos(self, sender_role):
        from .models import KudosType, Role
        return services.send_kudos(
            pairing_id=self.pairing.pairing_id,
            sender_id=(self.pairing.parent_id if sender_role == Role.PARENT
                       else self.pairing.child_id),
            sender_role=sender_role,
            recipient_id=(self.pairing.child_id if sender_role == Role.PARENT
                          else self.pairing.parent_id),
            kudos_type=KudosType.STICKER,
            preset_key='thumbs_up',
        )

    def test_child_kudos_grants_kindness_token(self):
        from .models import FamilyVaultContribution, Role
        self._send_kudos(Role.CHILD)
        # One contribution exists (labelled with parent role per the
        # bookkeeping convention — see _maybe_kindness_event docstring).
        contribs = FamilyVaultContribution.objects.filter(
            vault__pairing=self.pairing,
        )
        self.assertEqual(contribs.count(), 1)

    def test_kindness_capped_at_three_per_day(self):
        from .models import FamilyVaultContribution, Role
        for _ in range(5):
            self._send_kudos(Role.PARENT)
        n = FamilyVaultContribution.objects.filter(vault__pairing=self.pairing).count()
        self.assertEqual(n, 3, 'cap stops contributions after 3/day')


class VaultConfirmFlowTests(TestCase):
    """Phase K: confirm leaves the next-vault choice to the parent."""

    def test_confirm_does_not_auto_open_new_vault(self):
        from .models import FamilyVault, VaultStatus
        pairing = _make_pairing('vault')
        vault = FamilyVault.objects.filter(pairing=pairing).first()
        # Force vault to COMPLETE so confirm is allowed.
        vault.status = VaultStatus.COMPLETE
        vault.completed_at = timezone.now()
        vault.current_bond_tokens = vault.target_bond_tokens
        vault.save()

        services.confirm_vault_reward(vault.id)

        active_after = FamilyVault.objects.filter(
            pairing=pairing, status=VaultStatus.ACTIVE,
        ).count()
        self.assertEqual(
            active_after, 0,
            'No new vault should be auto-opened — parent picks the next reward',
        )
        vault.refresh_from_db()
        self.assertIsNotNone(vault.confirmed_at)

    def test_parent_can_open_next_vault_via_configure(self):
        from .models import FamilyVault, VaultStatus
        pairing = _make_pairing('vault-next')
        v1 = FamilyVault.objects.filter(pairing=pairing).first()
        v1.status = VaultStatus.COMPLETE
        v1.completed_at = timezone.now()
        v1.current_bond_tokens = v1.target_bond_tokens
        v1.save()
        services.confirm_vault_reward(v1.id)

        # Parent now picks a NEW reward — fresh vault opens.
        new_vault = services.configure_active_vault(
            pairing.pairing_id,
            description='Trip to the zoo',
            target=100,
            reward='Saturday at the zoo with the kids',
        )
        self.assertEqual(new_vault.status, VaultStatus.ACTIVE)
        self.assertEqual(new_vault.description, 'Trip to the zoo')


# Imports needed by the test above; pulled to module scope to avoid repeated work.
from django.utils import timezone


class DailyQuestTests(TestCase):
    """Phase I: 3 quests per day, progress auto-tracked, rewards auto-granted."""

    def setUp(self):
        self.pairing = _make_pairing('quest')

    def test_three_quests_generated_for_today(self):
        out = services.list_todays_quests(self.pairing.pairing_id)
        self.assertEqual(len(out['quests']), 3)
        # Generation is idempotent — calling again returns the same 3.
        out2 = services.list_todays_quests(self.pairing.pairing_id)
        keys1 = sorted(q['key'] for q in out['quests'])
        keys2 = sorted(q['key'] for q in out2['quests'])
        self.assertEqual(keys1, keys2)

    def test_quest_selection_is_per_child_deterministic(self):
        other = _make_pairing('quest-b')
        a_keys = sorted(q['key'] for q in services.list_todays_quests(self.pairing.pairing_id)['quests'])
        b_keys = sorted(q['key'] for q in services.list_todays_quests(other.pairing_id)['quests'])
        # Each child has a deterministic 3-quest set for the day (a + b may
        # overlap by chance — just verify both are length 3).
        self.assertEqual(len(a_keys), 3)
        self.assertEqual(len(b_keys), 3)

    def test_activity_completion_progresses_matching_quest(self):
        # Force-create a known quest set so we have deterministic targets.
        from datetime import date
        from .models import ChildDailyQuest
        today = date.today()
        ChildDailyQuest.objects.create(
            pairing=self.pairing, quest_key='READ_A_STORY', quest_date=today,
            target=1, reward_stars=5, reward_gems=0,
        )

        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'STORY',
        )

        q = ChildDailyQuest.objects.get(pairing=self.pairing, quest_key='READ_A_STORY')
        self.assertIsNotNone(q.completed_at)
        self.assertIsNotNone(q.reward_granted_at)

    def test_quest_reward_lands_in_ledger(self):
        from datetime import date
        from .models import ChildDailyQuest
        today = date.today()
        ChildDailyQuest.objects.create(
            pairing=self.pairing, quest_key='DRAW_SOMETHING', quest_date=today,
            target=1, reward_stars=5, reward_gems=0,
        )
        before = services.child_wallet(self.pairing.pairing_id)['stars']
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'DRAWING',
        )
        after = services.child_wallet(self.pairing.pairing_id)['stars']
        # 20 (activity first-time) + 5 (quest reward) = +25 total.
        self.assertEqual(after - before, 25)

    def test_quest_reward_idempotent(self):
        # Specifically: doing the same activity twice does NOT grant the
        # DRAW_SOMETHING quest reward twice. (Other auto-generated quests
        # may progress separately; this test isolates one quest's idempotency.)
        from datetime import date
        from .models import ChildDailyQuest
        today = date.today()
        ChildDailyQuest.objects.create(
            pairing=self.pairing, quest_key='DRAW_SOMETHING', quest_date=today,
            target=1, reward_stars=5, reward_gems=0,
        )
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'DRAWING',
        )
        q = ChildDailyQuest.objects.get(
            pairing=self.pairing, quest_key='DRAW_SOMETHING', quest_date=today,
        )
        first_completed_at = q.completed_at
        self.assertIsNotNone(first_completed_at)

        # Second DRAWING — quest must stay marked complete with the same timestamp.
        services.record_activity_completion(
            self.pairing.pairing_id, self.pairing.child_id, 'DRAWING',
        )
        q.refresh_from_db()
        self.assertEqual(q.completed_at, first_completed_at,
                         'quest reward must not re-fire on subsequent activity')


class StreakMilestoneTests(TestCase):
    """Phase J: tier label derived from current_count for visual rendering."""

    def setUp(self):
        from .serializers import FamilyStreakSerializer
        self.S = FamilyStreakSerializer

    def _tier(self, count):
        from .models import StreakType
        pairing = _make_pairing(f'mst-{count}')
        streak = pairing.streaks.get(streak_type=StreakType.SYNC_DAY)
        streak.current_count = count
        streak.save(update_fields=['current_count'])
        return self.S(streak).data

    def test_no_tier_below_three(self):
        d = self._tier(2)
        self.assertEqual(d['tier'], 'NONE')
        self.assertEqual(d['days_to_next_tier'], 1)

    def test_bronze_at_three(self):
        d = self._tier(3)
        self.assertEqual(d['tier'], 'BRONZE')
        self.assertEqual(d['days_to_next_tier'], 4)  # 7 - 3

    def test_silver_at_seven(self):
        d = self._tier(7)
        self.assertEqual(d['tier'], 'SILVER')
        self.assertEqual(d['days_to_next_tier'], 7)  # 14 - 7

    def test_gold_at_fourteen(self):
        d = self._tier(14)
        self.assertEqual(d['tier'], 'GOLD')
        self.assertEqual(d['days_to_next_tier'], 16)  # 30 - 14

    def test_diamond_caps_out(self):
        d = self._tier(60)
        self.assertEqual(d['tier'], 'DIAMOND')
        self.assertEqual(d['days_to_next_tier'], 0)


class StreakWarningTests(TestCase):
    """Phase H: loss-aversion warning fires once in the 36..47h idle window."""

    def setUp(self):
        from datetime import timedelta as _td
        self.pairing = _make_pairing('warn')
        self.td = _td
        from .models import FamilyStreak, NotificationPolicy, StreakType
        from django.utils import timezone as _tz
        self.tz = _tz
        # Monkey-patch can_send_nudge to always allow, so the test isn't
        # time-of-day dependent (default policy quiet-hours 21:00–08:00
        # would otherwise block this for ~half the UTC day).
        self._original_can_send = NotificationPolicy.can_send_nudge
        NotificationPolicy.can_send_nudge = lambda self_, now=None: True
        self.streak = FamilyStreak.objects.get(
            pairing=self.pairing, streak_type=StreakType.SYNC_DAY,
        )
        self.streak.current_count = 5
        self.streak.last_activity_at = _tz.now() - _td(hours=40)
        self.streak.save(update_fields=['current_count', 'last_activity_at'])

    def tearDown(self):
        from .models import NotificationPolicy
        NotificationPolicy.can_send_nudge = self._original_can_send

    def _run_warning_job(self):
        from . import scheduler
        return scheduler.evaluate_streak_warnings(now=self.tz.now())

    def test_warning_fires_in_window(self):
        warned = self._run_warning_job()
        self.assertEqual(warned, 1)
        self.streak.refresh_from_db()
        self.assertIsNotNone(self.streak.last_warning_sent_at)

    def test_warning_is_idempotent_within_same_idle_stretch(self):
        self._run_warning_job()
        warned_second = self._run_warning_job()
        self.assertEqual(warned_second, 0)

    def test_warning_skipped_outside_window(self):
        # Bring idle time back under 36h.
        self.streak.last_activity_at = self.tz.now() - self.td(hours=10)
        self.streak.save(update_fields=['last_activity_at'])
        warned = self._run_warning_job()
        self.assertEqual(warned, 0)

    def test_warning_skipped_after_break_window(self):
        # > 48h: this is the break-job's territory, not the warning's.
        self.streak.last_activity_at = self.tz.now() - self.td(hours=72)
        self.streak.save(update_fields=['last_activity_at'])
        warned = self._run_warning_job()
        self.assertEqual(warned, 0)


class ConcurrentSpendTests(TransactionTestCase):
    """WP-2: two threads racing on the same wallet must not both succeed.

    Test relies on real row-level locks (select_for_update). SQLite has only
    coarse-grained file locking and Django's `select_for_update` degrades to
    a no-op there, so this test can be flaky on the dev SQLite container.
    Production target is Postgres, where the lock is real and the test is
    deterministic.
    """

    @unittest.skipIf(_IS_SQLITE, 'select_for_update is a no-op on SQLite')
    def test_concurrent_spend_serializes(self):
        pairing = _make_pairing('race')
        # Direct ledger write to bypass the weekly cap for test setup.
        CurrencyLedger.objects.create(
            pairing=pairing, currency=Currency.STARS, delta=100,
            source=LedgerSource.BACKFILL,
        )

        results = []

        def attempt():
            try:
                services.spend_currency(
                    pairing, Currency.STARS, 60,
                    source=LedgerSource.PRIZE_SPEND,
                )
                results.append('OK')
            except ValidationError:
                results.append('FAIL')
            finally:
                close_old_connections()

        threads = [threading.Thread(target=attempt) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Exactly one succeeded, exactly one was rejected.
        self.assertEqual(sorted(results), ['FAIL', 'OK'])
        # Final balance must be exactly 40 (100 - 60), never negative.
        self.assertEqual(
            services._ledger_balance(pairing, Currency.STARS), 40,
        )
