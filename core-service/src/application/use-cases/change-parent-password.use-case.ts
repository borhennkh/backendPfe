import {
  HttpException,
  HttpStatus,
  Injectable,
  Logger,
} from '@nestjs/common';
import { KeycloakAdminClient } from '../../infrastructure/keycloak/keycloak-admin.client';

export interface ChangeParentPasswordCommand {
  keycloakUserId:  string;
  username:        string;
  currentPassword: string;
  newPassword:     string;
}

@Injectable()
export class ChangeParentPasswordUseCase {
  private readonly logger = new Logger(ChangeParentPasswordUseCase.name);

  constructor(private readonly keycloak: KeycloakAdminClient) {}

  async execute(command: ChangeParentPasswordCommand): Promise<void> {
    // 1. Re-authenticate with the current password to confirm the user's
    //    identity before allowing a credential rotation.
    const isCurrentValid = await this.keycloak.verifyUserPassword(
      command.username,
      command.currentPassword,
    );
    if (!isCurrentValid) {
      throw new HttpException(
        { code: 'CURRENT_PASSWORD_INVALID', message: 'Current password is incorrect.' },
        HttpStatus.BAD_REQUEST,
      );
    }

    // 2. Acquire an admin token and reset the password.
    const adminToken = await this.keycloak.getAdminToken();
    await this.keycloak.resetPassword(adminToken, command.keycloakUserId, command.newPassword);

    this.logger.log(`Parent password changed: keycloakId=${command.keycloakUserId}`);
  }
}
