"""Backfill the CurrencyLedger from pre-ledger historical data.

Mirrors every prior grant (TaskCompletion stars/gems, SurpriseGift stars,
verified CoAdventure rewards, FamilyVaultContribution BondTokens) and every
prior spend (TimePurchase REQUESTED/APPROVED, PrizeRedemption non-DENIED)
into the ledger so wallet sums match what the old aggregation produced.

Idempotent: re-running detects existing BACKFILL rows by (source, source_id)
and skips them. Weekly cap is BYPASSED here — backfill is replaying history,
not granting new value.
"""

from django.db import migrations


def backfill(apps, schema_editor):
    CurrencyLedger = apps.get_model('gamification', 'CurrencyLedger')
    TaskCompletion = apps.get_model('gamification', 'TaskCompletion')
    SurpriseGift = apps.get_model('gamification', 'SurpriseGift')
    CoAdventure = apps.get_model('gamification', 'CoAdventure')
    FamilyVaultContribution = apps.get_model('gamification', 'FamilyVaultContribution')
    TimePurchase = apps.get_model('gamification', 'TimePurchase')
    PrizeRedemption = apps.get_model('gamification', 'PrizeRedemption')

    STARS = 'STARS'
    GEMS = 'GEMS'
    BOND_TOKENS = 'BOND_TOKENS'
    BACKFILL = 'BACKFILL'

    # Existing backfill rows we don't want to duplicate.
    existing = set(
        CurrencyLedger.objects
        .filter(source=BACKFILL)
        .values_list('currency', 'source_id')
    )

    def already(currency, source_id):
        return (currency, str(source_id)) in existing

    rows = []

    # TaskCompletion grants
    for tc in TaskCompletion.objects.exclude(pairing__isnull=True):
        if tc.stars_awarded and not already(STARS, tc.id):
            rows.append(CurrencyLedger(
                pairing=tc.pairing, currency=STARS, delta=int(tc.stars_awarded),
                source=BACKFILL, source_id=str(tc.id),
                metadata={'origin': 'TaskCompletion', 'activity_type': tc.activity_type},
            ))
        if tc.gems_awarded and not already(GEMS, tc.id):
            rows.append(CurrencyLedger(
                pairing=tc.pairing, currency=GEMS, delta=int(tc.gems_awarded),
                source=BACKFILL, source_id=str(tc.id),
                metadata={'origin': 'TaskCompletion', 'activity_type': tc.activity_type},
            ))

    # Surprise gifts (Stars)
    for g in SurpriseGift.objects.exclude(pairing__isnull=True):
        if g.stars and not already(STARS, g.id):
            rows.append(CurrencyLedger(
                pairing=g.pairing, currency=STARS, delta=int(g.stars),
                source=BACKFILL, source_id=str(g.id),
                metadata={'origin': 'SurpriseGift'},
            ))

    # Verified co-adventures — reward_stars + reward_gems were already counted
    # toward the old `child_score`, so they belong in the backfill.
    for a in CoAdventure.objects.filter(status='VERIFIED').exclude(pairing__isnull=True):
        if a.reward_stars and not already(STARS, a.id):
            rows.append(CurrencyLedger(
                pairing=a.pairing, currency=STARS, delta=int(a.reward_stars),
                source=BACKFILL, source_id=str(a.id),
                metadata={'origin': 'CoAdventure'},
            ))
        if a.reward_gems and not already(GEMS, a.id):
            rows.append(CurrencyLedger(
                pairing=a.pairing, currency=GEMS, delta=int(a.reward_gems),
                source=BACKFILL, source_id=str(a.id),
                metadata={'origin': 'CoAdventure'},
            ))

    # BondTokens via vault contributions
    for c in FamilyVaultContribution.objects.all():
        pairing = c.vault.pairing
        if c.tokens_added and not already(BOND_TOKENS, c.id):
            rows.append(CurrencyLedger(
                pairing=pairing, currency=BOND_TOKENS, delta=int(c.tokens_added),
                source=BACKFILL, source_id=str(c.id),
                metadata={'origin': 'FamilyVaultContribution', 'role': c.contributor_role},
            ))

    # Spends: any TimePurchase that wasn't DENIED counted as a real spend in
    # the old wallet logic. Mirror it as a negative ledger entry.
    for tp in TimePurchase.objects.exclude(pairing__isnull=True).exclude(status='DENIED'):
        if tp.stars_cost and not already(STARS, tp.id):
            rows.append(CurrencyLedger(
                pairing=tp.pairing, currency=STARS, delta=-int(tp.stars_cost),
                source=BACKFILL, source_id=str(tp.id),
                metadata={'origin': 'TimePurchase', 'status': tp.status},
            ))

    # Spends: PrizeRedemption (any non-DENIED status counted as spent).
    for r in PrizeRedemption.objects.exclude(pairing__isnull=True).exclude(status='DENIED'):
        if r.stars_spent and not already(STARS, r.id):
            rows.append(CurrencyLedger(
                pairing=r.pairing, currency=STARS, delta=-int(r.stars_spent),
                source=BACKFILL, source_id=str(r.id),
                metadata={'origin': 'PrizeRedemption', 'status': r.status},
            ))
        if r.gems_spent and not already(GEMS, r.id):
            rows.append(CurrencyLedger(
                pairing=r.pairing, currency=GEMS, delta=-int(r.gems_spent),
                source=BACKFILL, source_id=str(r.id),
                metadata={'origin': 'PrizeRedemption', 'status': r.status},
            ))

    if rows:
        CurrencyLedger.objects.bulk_create(rows, batch_size=500)


def unback(apps, schema_editor):
    CurrencyLedger = apps.get_model('gamification', 'CurrencyLedger')
    CurrencyLedger.objects.filter(source='BACKFILL').delete()


class Migration(migrations.Migration):
    dependencies = [
        ('gamification', '0005_currencyledger'),
    ]
    operations = [
        migrations.RunPython(backfill, reverse_code=unback),
    ]
