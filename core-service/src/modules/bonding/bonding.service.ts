/**
 * Bonding service — thin HTTP shim that the core-service uses to talk to
 * the Django gamification service (which owns all bonding state).
 *
 * Two responsibilities:
 *
 *  1. notifyPairingInit(pairingId, parentId, childId, ageGroup):
 *     Fires the `/api/v2/gamification/internal/pairing-init` POST so the
 *     gamification service can create FamilyVault / InfluenceAccount /
 *     NotificationPolicy / FamilyStreak rows for the new pairing.
 *
 *  2. fetchBondingConfig(pairingId):
 *     Mirrors the spec's GET /core/pairing/:id/bonding-config response by
 *     proxying through to the Django service. Cached in-process for 60s
 *     to match the cache TTL stipulated by the spec.
 *
 * Everything here is best-effort: if the gamification service is down,
 * the existing pairing flow is NOT blocked. We log and continue.
 */

import { Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';

type BondingConfig = {
  bondingEnabled: boolean;
  ageGroup: 'TODDLER' | 'JUNIOR' | 'TWEEN';
  parentAvatarId: string | null;
  activeVaultId: string | null;
};

@Injectable()
export class BondingService {
  private readonly logger = new Logger(BondingService.name);
  private readonly cache = new Map<string, { value: BondingConfig; expiresAt: number }>();
  private readonly cacheTtlMs = 60_000;

  constructor(private readonly config: ConfigService) {}

  private get baseUrl(): string {
    return (
      this.config.get<string>('GAMIFICATION_SERVICE_URL') ??
      'http://localhost:8001'
    );
  }

  async notifyPairingInit(input: {
    pairingId: string;
    parentId: string;
    childId: string;
    ageGroup?: 'TODDLER' | 'JUNIOR' | 'TWEEN';
  }): Promise<void> {
    this.logger.log(`[DEBUG] notifyPairingInit called: pairingId=${input.pairingId}, parentId=${input.parentId}, childId=${input.childId}`);
    const body = JSON.stringify({
      pairing_id: input.pairingId,
      parent_id: input.parentId,
      child_id: input.childId,
      age_group: input.ageGroup ?? 'JUNIOR',
    });
    try {
      const url = `${this.baseUrl}/api/v2/gamification/internal/pairing-init`;
      this.logger.log(`[DEBUG] Calling Django endpoint: ${url}`);
      const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body,
      });
      this.logger.log(`[DEBUG] Django response status: ${res.status}`);
      if (!res.ok) {
        this.logger.warn(`pairing-init notify failed ${res.status}: ${await res.text()}`);
      } else {
        this.logger.log(`[DEBUG] pairing-init notify succeeded`);
      }
    } catch (err) {
      // Never block the pairing flow if the gamification service is down.
      this.logger.warn(
        `pairing-init notify error (continuing): ${(err as Error).message}`,
      );
    }
  }

  async fetchBondingConfig(pairingId: string): Promise<BondingConfig> {
    const cached = this.cache.get(pairingId);
    if (cached && cached.expiresAt > Date.now()) {
      return cached.value;
    }
    const fallback: BondingConfig = {
      bondingEnabled: false,
      ageGroup: 'JUNIOR',
      parentAvatarId: null,
      activeVaultId: null,
    };
    try {
      const res = await fetch(
        `${this.baseUrl}/api/v2/gamification/core/pairing/${encodeURIComponent(pairingId)}/bonding-config`,
        { headers: { Accept: 'application/json' } },
      );
      if (!res.ok) {
        return fallback;
      }
      const value = (await res.json()) as BondingConfig;
      this.cache.set(pairingId, { value, expiresAt: Date.now() + this.cacheTtlMs });
      return value;
    } catch (err) {
      this.logger.warn(`bonding-config fetch error: ${(err as Error).message}`);
      return fallback;
    }
  }
}
