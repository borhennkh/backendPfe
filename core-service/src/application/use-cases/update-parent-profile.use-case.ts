import { Injectable, Logger } from '@nestjs/common';
import { KeycloakAdminClient } from '../../infrastructure/keycloak/keycloak-admin.client';

export interface UpdateParentProfileCommand {
  keycloakUserId: string;
  firstName:      string;
}

@Injectable()
export class UpdateParentProfileUseCase {
  private readonly logger = new Logger(UpdateParentProfileUseCase.name);

  constructor(private readonly keycloak: KeycloakAdminClient) {}

  async execute(command: UpdateParentProfileCommand): Promise<void> {
    const adminToken = await this.keycloak.getAdminToken();
    await this.keycloak.updateUser(adminToken, command.keycloakUserId, {
      firstName: command.firstName,
    });
    this.logger.log(`Parent profile updated: keycloakId=${command.keycloakUserId}`);
  }
}
