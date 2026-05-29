import { Module } from '@nestjs/common'
import { HttpModule } from '@nestjs/axios'
import { KeycloakAdminService } from './keycloak-admin.service'
import { KeycloakAdminController } from './keycloak-admin.controller'

@Module({
  imports: [HttpModule],
  controllers: [KeycloakAdminController],
  providers: [KeycloakAdminService],
})
export class KeycloakAdminModule {}
