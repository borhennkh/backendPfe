import { Module } from '@nestjs/common'
import { HttpModule } from '@nestjs/axios'
import { ConfigModule } from '@nestjs/config'
import { JwtModule } from '@nestjs/jwt'

import { AdminAuthModule } from './admin-auth.module'
import { AdminAuthController } from './admin-auth.controller'
import { AdminAuthService } from './admin-auth.service'

import { KeycloakAdminModule } from './keycloak-admin.module'
import { KeycloakAdminService } from './keycloak-admin.service'
import { KeycloakAdminController } from './keycloak-admin.controller'

import { StoryAdminModule } from './story-admin.module'
import { StoryAdminService } from './story-admin.service'
import { StoryAdminController } from './story-admin.controller'

import { MonitoringAdminModule } from './monitoring-admin.module'

import { ContainerAdminModule } from './container-admin.module'
import { ContainerAdminService } from './container-admin.service'
import { ContainerAdminController } from './container-admin.controller'

@Module({
  imports: [
    HttpModule,
    ConfigModule.forRoot(),
    JwtModule.register({ global: true }),
    AdminAuthModule,
    KeycloakAdminModule,
    StoryAdminModule,
    MonitoringAdminModule,
    ContainerAdminModule,
  ],
  controllers: [
    AdminAuthController,
    KeycloakAdminController,
    StoryAdminController,
    ContainerAdminController,
  ],
  providers: [
    AdminAuthService,
    KeycloakAdminService,
    StoryAdminService,
    ContainerAdminService,
  ],
  exports: [
    AdminAuthService,
    KeycloakAdminService,
    StoryAdminService,
    ContainerAdminService,
  ],
})
export class AdminModule {}
