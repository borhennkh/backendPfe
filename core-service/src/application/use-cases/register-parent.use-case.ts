import { Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { KeycloakAdminClient } from '../../infrastructure/keycloak/keycloak-admin.client';

export interface RegisterParentCommand {
  firstName: string;
  lastName:  string;
  email:     string;
  password:  string;
}

export interface RegisterParentResult {
  keycloakUserId: string;
}

@Injectable()
export class RegisterParentUseCase {
  private readonly logger = new Logger(RegisterParentUseCase.name);

  constructor(
    private readonly keycloak: KeycloakAdminClient,
    private readonly config:   ConfigService,
  ) {}

  async execute(command: RegisterParentCommand): Promise<RegisterParentResult> {
    const parentRole = this.config.get<string>('KEYCLOAK_PARENT_ROLE', 'PARENT');

    // 1. Obtain a master-realm admin token.
    const adminToken = await this.keycloak.getAdminToken();

    // 2. Create the user in the target realm.
    const username = command.email.split('@')[0];
    const userId   = await this.keycloak.createUser(adminToken, {
      username,
      email:     command.email,
      firstName: command.firstName,
      lastName:  command.lastName,
      password:  command.password,
    });

    // 3. Assign the PARENT realm role.
    await this.keycloak.assignRealmRole(adminToken, userId, parentRole);

    this.logger.log(`Parent registered: ${command.email} (keycloakId=${userId})`);
    return { keycloakUserId: userId };
  }
}
