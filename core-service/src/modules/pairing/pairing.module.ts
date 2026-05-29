import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { DeviceModule } from '../device/device.module';
import { BondingModule } from '../bonding/bonding.module';
import { SecurityModule } from '../../infrastructure/security/security.module';
import { CompletePairingUseCase } from '../../application/use-cases/complete-pairing.use-case';
import { PairingController } from './pairing.controller';
import { ChildOrmEntity } from '../../infrastructure/persistence/orm-entities/child.orm-entity';
import { ChildTypeOrmRepository } from '../../infrastructure/persistence/repositories/child.typeorm.repository';
import { CHILD_REPOSITORY } from '../../domain/repositories/child.repository';

@Module({
  imports: [
    TypeOrmModule.forFeature([ChildOrmEntity]),
    // Provides DEVICE_REPOSITORY and PAIRING_SESSION_REPOSITORY tokens
    DeviceModule,
    // Provides BondingService for gamification initialization
    BondingModule,
    // Provides TokenService and CryptoService
    SecurityModule,
  ],
  providers: [
    { provide: CHILD_REPOSITORY, useClass: ChildTypeOrmRepository },
    CompletePairingUseCase,
  ],
  controllers: [PairingController],
})
export class PairingModule {}
