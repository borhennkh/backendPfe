/**
 * Bonding controller — exposes the bonding-config endpoint to client apps.
 *
 *   GET  /core/pairing/:id/bonding-config
 *   POST /core/pairing/:id/init-bonding   (internal helper, used after pairing complete)
 *
 * The state lives in the Django gamification service; this controller is a
 * thin facade so both apps can hit the existing core-service host.
 */

import { Body, Controller, Get, Param, Post } from '@nestjs/common';

import { BondingService } from './bonding.service';

@Controller('core/pairing')
export class BondingController {
  constructor(private readonly bondingService: BondingService) {}

  @Get(':pairingId/bonding-config')
  async getBondingConfig(@Param('pairingId') pairingId: string) {
    return this.bondingService.fetchBondingConfig(pairingId);
  }

  @Post(':pairingId/init-bonding')
  async initBonding(
    @Param('pairingId') pairingId: string,
    @Body()
    body: {
      parentId: string;
      childId: string;
      ageGroup?: 'TODDLER' | 'JUNIOR' | 'TWEEN';
    },
  ) {
    await this.bondingService.notifyPairingInit({
      pairingId,
      parentId: body.parentId,
      childId: body.childId,
      ageGroup: body.ageGroup,
    });
    return { ok: true };
  }
}
