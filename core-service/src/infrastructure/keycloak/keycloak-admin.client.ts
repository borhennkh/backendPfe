import {
  HttpException,
  HttpStatus,
  Injectable,
  Logger,
  ServiceUnavailableException,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';

/**
 * Server-side client for the Keycloak admin API and OIDC token endpoints.
 *
 * Encapsulates the master-realm admin authentication, user CRUD, role
 * mapping and password verification flows.  All Keycloak admin credentials
 * are held server-side and never reach the mobile client.
 */
@Injectable()
export class KeycloakAdminClient {
  private readonly logger = new Logger(KeycloakAdminClient.name);

  constructor(private readonly config: ConfigService) {}

  // ── Configuration helpers ──────────────────────────────────────────────

  private baseUrl(): string {
    return this.config.getOrThrow<string>('KEYCLOAK_BASE_URL').replace(/\/$/, '');
  }

  private realm(): string {
    return this.config.getOrThrow<string>('KEYCLOAK_REALM');
  }

  // ── Master-realm admin token ───────────────────────────────────────────

  /** Acquire an admin token using the configured admin-cli credentials. */
  async getAdminToken(): Promise<string> {
    const username = this.config.getOrThrow<string>('KEYCLOAK_ADMIN');
    const password = this.config.getOrThrow<string>('KEYCLOAK_ADMIN_PASSWORD');
    const url      = `${this.baseUrl()}/realms/master/protocol/openid-connect/token`;
    const body     = new URLSearchParams({
      grant_type: 'password',
      client_id:  'admin-cli',
      username,
      password,
    });

    let response: Response;
    try {
      response = await fetch(url, {
        method:  'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body,
      });
    } catch (err) {
      this.logger.error('Cannot reach Keycloak for admin token', err as Error);
      throw new ServiceUnavailableException({
        code:    'KEYCLOAK_UNREACHABLE',
        message: 'Identity service is temporarily unavailable. Please try again.',
      });
    }

    if (!response.ok) {
      const text = await response.text();
      this.logger.error(`Admin token request failed (${response.status}): ${text}`);
      throw new ServiceUnavailableException({
        code:    'KEYCLOAK_ADMIN_AUTH_FAILED',
        message: 'Identity service is misconfigured. Please contact support.',
      });
    }

    const data = (await response.json()) as { access_token?: string };
    if (!data.access_token) {
      throw new ServiceUnavailableException({
        code:    'KEYCLOAK_ADMIN_AUTH_FAILED',
        message: 'Identity service did not return a usable token.',
      });
    }
    return data.access_token;
  }

  // ── User operations ────────────────────────────────────────────────────

  /** Create a user in the target realm. Returns the new Keycloak user id. */
  async createUser(
    adminToken: string,
    user: {
      username:  string;
      email:     string;
      firstName: string;
      lastName:  string;
      password:  string;
    },
  ): Promise<string> {
    const url = `${this.baseUrl()}/admin/realms/${this.realm()}/users`;

    let response: Response;
    try {
      response = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type':  'application/json',
          Authorization:   `Bearer ${adminToken}`,
        },
        body: JSON.stringify({
          username:      user.username,
          email:         user.email,
          firstName:     user.firstName,
          lastName:      user.lastName,
          enabled:       true,
          emailVerified: true,
          credentials: [
            { type: 'password', value: user.password, temporary: false },
          ],
        }),
      });
    } catch (err) {
      this.logger.error('Cannot reach Keycloak to create user', err as Error);
      throw new ServiceUnavailableException({
        code:    'KEYCLOAK_UNREACHABLE',
        message: 'Identity service is temporarily unavailable. Please try again.',
      });
    }

    if (response.status === 201) {
      const location = response.headers.get('location');
      if (!location) {
        throw new HttpException(
          { code: 'KEYCLOAK_USER_LOCATION_MISSING', message: 'Internal registration error.' },
          HttpStatus.INTERNAL_SERVER_ERROR,
        );
      }
      return location.split('/').pop()!;
    }

    if (response.status === 409) {
      throw new HttpException(
        { code: 'EMAIL_ALREADY_REGISTERED', message: 'Email already registered. Please use a different email or log in.' },
        HttpStatus.CONFLICT,
      );
    }

    const text = await response.text();
    this.logger.error(`Create user failed (${response.status}): ${text}`);
    throw new HttpException(
      { code: 'KEYCLOAK_CREATE_USER_FAILED', message: 'Registration failed. Please try again.' },
      HttpStatus.BAD_GATEWAY,
    );
  }

  /** Assign a realm role to a user by role name. */
  async assignRealmRole(adminToken: string, userId: string, roleName: string): Promise<void> {
    const roleUrl = `${this.baseUrl()}/admin/realms/${this.realm()}/roles/${encodeURIComponent(roleName)}`;
    const roleRes = await fetch(roleUrl, {
      headers: { Authorization: `Bearer ${adminToken}` },
    });

    if (!roleRes.ok) {
      this.logger.error(`Role lookup failed for "${roleName}" (${roleRes.status})`);
      throw new HttpException(
        { code: 'KEYCLOAK_ROLE_LOOKUP_FAILED', message: 'Account created but role assignment failed. Please contact support.' },
        HttpStatus.BAD_GATEWAY,
      );
    }
    const role = (await roleRes.json()) as { id: string; name: string };

    const mappingUrl = `${this.baseUrl()}/admin/realms/${this.realm()}/users/${userId}/role-mappings/realm`;
    const mappingRes = await fetch(mappingUrl, {
      method: 'POST',
      headers: {
        'Content-Type':  'application/json',
        Authorization:   `Bearer ${adminToken}`,
      },
      body: JSON.stringify([{ id: role.id, name: role.name }]),
    });

    if (mappingRes.status !== 204) {
      const text = await mappingRes.text();
      this.logger.warn(`Role assignment non-204 (${mappingRes.status}): ${text}`);
      throw new HttpException(
        { code: 'KEYCLOAK_ROLE_ASSIGN_FAILED', message: 'Account created but role assignment failed. Please contact support.' },
        HttpStatus.BAD_GATEWAY,
      );
    }
  }

  /** Update one or more attributes on a user (firstName, lastName, email, ...). */
  async updateUser(
    adminToken: string,
    userId:     string,
    fields:     Record<string, unknown>,
  ): Promise<void> {
    const url = `${this.baseUrl()}/admin/realms/${this.realm()}/users/${userId}`;
    const response = await fetch(url, {
      method: 'PUT',
      headers: {
        'Content-Type':  'application/json',
        Authorization:   `Bearer ${adminToken}`,
      },
      body: JSON.stringify(fields),
    });

    if (response.status !== 204 && response.status !== 200) {
      const text = await response.text();
      this.logger.error(`Update user failed (${response.status}): ${text}`);
      throw new HttpException(
        { code: 'KEYCLOAK_UPDATE_USER_FAILED', message: 'Profile update failed. Please try again.' },
        HttpStatus.BAD_GATEWAY,
      );
    }
  }

  /** Reset a user's password (admin operation, does not require the old password). */
  async resetPassword(adminToken: string, userId: string, newPassword: string): Promise<void> {
    const url = `${this.baseUrl()}/admin/realms/${this.realm()}/users/${userId}/reset-password`;
    const response = await fetch(url, {
      method: 'PUT',
      headers: {
        'Content-Type':  'application/json',
        Authorization:   `Bearer ${adminToken}`,
      },
      body: JSON.stringify({ type: 'password', value: newPassword, temporary: false }),
    });

    if (response.status !== 204 && response.status !== 200) {
      const text = await response.text();
      this.logger.error(`Reset password failed (${response.status}): ${text}`);
      throw new HttpException(
        { code: 'KEYCLOAK_RESET_PASSWORD_FAILED', message: 'Password update failed. Please try again.' },
        HttpStatus.BAD_GATEWAY,
      );
    }
  }

  // ── Password verification (OIDC password grant, not admin API) ─────────

  /**
   * Verify a user's current password by attempting an OIDC password grant
   * against the target realm.  Returns true if the credentials are valid.
   */
  async verifyUserPassword(username: string, password: string): Promise<boolean> {
    const url  = `${this.baseUrl()}/realms/${this.realm()}/protocol/openid-connect/token`;
    const body = new URLSearchParams({
      grant_type: 'password',
      client_id:  'mobile-app',
      username,
      password,
    });

    let response: Response;
    try {
      response = await fetch(url, {
        method:  'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body,
      });
    } catch (err) {
      this.logger.error('Cannot reach Keycloak for password verification', err as Error);
      throw new ServiceUnavailableException({
        code:    'KEYCLOAK_UNREACHABLE',
        message: 'Identity service is temporarily unavailable. Please try again.',
      });
    }

    return response.ok;
  }
}
