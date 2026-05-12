import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';

import { BondingController } from './bonding.controller';
import { BondingService } from './bonding.service';

@Module({
  imports: [ConfigModule],
  controllers: [BondingController],
  providers: [BondingService],
  exports: [BondingService],
})
export class BondingModule {}
