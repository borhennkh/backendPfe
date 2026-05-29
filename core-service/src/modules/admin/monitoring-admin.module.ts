import { Module } from '@nestjs/common'
import { HttpModule } from '@nestjs/axios'
import { TypeOrmModule } from '@nestjs/typeorm'
import { MonitoringAdminService } from './monitoring-admin.service'
import { MonitoringAdminController } from './monitoring-admin.controller'
import { DeviceOrmEntity } from '../../infrastructure/persistence/orm-entities/device.orm-entity'
import { PairingSessionOrmEntity } from '../../infrastructure/persistence/orm-entities/pairing-session.orm-entity'

@Module({
  imports: [
    HttpModule,
    TypeOrmModule.forFeature([DeviceOrmEntity, PairingSessionOrmEntity]),
  ],
  controllers: [MonitoringAdminController],
  providers: [MonitoringAdminService],
  exports: [MonitoringAdminService],
})
export class MonitoringAdminModule {}
