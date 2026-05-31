import { Module } from '@nestjs/common'
import { ContainerAdminService } from './container-admin.service'
import { ContainerAdminController } from './container-admin.controller'

@Module({
  controllers: [ContainerAdminController],
  providers: [ContainerAdminService],
})
export class ContainerAdminModule {}
