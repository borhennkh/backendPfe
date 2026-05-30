import { Module } from '@nestjs/common';
import { KeycloakAdminClient } from './keycloak-admin.client';

/**
 * Provides the server-side Keycloak admin client.  Any feature module that
 * needs to call the Keycloak admin API (registration, profile updates,
 * password reset, role assignment) should import this module.
 */
@Module({
  providers: [KeycloakAdminClient],
  exports: [KeycloakAdminClient],
})
export class KeycloakModule {}
