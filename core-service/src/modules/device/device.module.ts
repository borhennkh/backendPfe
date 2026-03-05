import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { DeviceOrmEntity } from '../../infrastructure/persistence/orm-entities/device.orm-entity';
import { PairingSessionOrmEntity } from '../../infrastructure/persistence/orm-entities/pairing-session.orm-entity';
import { DeviceTypeOrmRepository } from '../../infrastructure/persistence/repositories/device.typeorm.repository';
import { PairingSessionTypeOrmRepository } from '../../infrastructure/persistence/repositories/pairing-session.typeorm.repository';
import { DEVICE_REPOSITORY } from '../../domain/repositories/device.repository';
import { PAIRING_SESSION_REPOSITORY } from '../../domain/repositories/pairing-session.repository';
import { RefreshDeviceTokenUseCase } from '../../application/use-cases/refresh-device-token.use-case';
import { SecurityModule } from '../../infrastructure/security/security.module';
import { DeviceController } from './device.controller';

@Module({
  imports: [
    TypeOrmModule.forFeature([DeviceOrmEntity, PairingSessionOrmEntity]),
    // Provides TokenService and CryptoService for RefreshDeviceTokenUseCase
    SecurityModule,
  ],
  providers: [
    { provide: DEVICE_REPOSITORY, useClass: DeviceTypeOrmRepository },
    { provide: PAIRING_SESSION_REPOSITORY, useClass: PairingSessionTypeOrmRepository },
    RefreshDeviceTokenUseCase,
  ],
  controllers: [DeviceController],
  exports: [DEVICE_REPOSITORY, PAIRING_SESSION_REPOSITORY],
})
export class DeviceModule {}
