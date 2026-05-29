import { Injectable } from '@nestjs/common'
import { HttpService } from '@nestjs/axios'
import { ConfigService } from '@nestjs/config'

@Injectable()
export class KeycloakAdminService {
  private keycloakUrl: string
  private adminUsername: string
  private adminPassword: string
  private clientId: string
  private clientSecret: string
  private realm: string
  private accessToken!: string
  private tokenExpiry!: Date

  constructor(
    private httpService: HttpService,
    private configService: ConfigService,
  ) {
    this.keycloakUrl = this.configService.get('KEYCLOAK_URL') || 'http://localhost:8080'
    this.adminUsername = this.configService.get('KEYCLOAK_ADMIN') || 'admin'
    this.adminPassword = this.configService.get('KEYCLOAK_ADMIN_PASSWORD') || 'admin'
    this.clientId = this.configService.get('KEYCLOAK_CLIENT_ID') || 'admin-cli'
    this.clientSecret = this.configService.get('KEYCLOAK_CLIENT_SECRET') || ''
    this.realm = this.configService.get('KEYCLOAK_REALM') || 'kids-app'
  }

  async getAccessToken(): Promise<string> {
    // Return cached token if valid
    if (this.accessToken && this.tokenExpiry && this.tokenExpiry > new Date()) {
      return this.accessToken
    }

    try {
      const response = await this.httpService
        .post(
          `${this.keycloakUrl}/realms/master/protocol/openid-connect/token`,
          {
            grant_type: 'password',
            client_id: this.clientId,
            username: this.adminUsername,
            password: this.adminPassword,
            ...(this.clientSecret && { client_secret: this.clientSecret }),
          },
          { headers: { 'Content-Type': 'application/x-www-form-urlencoded' } },
        )
        .toPromise()

      this.accessToken = response!.data.access_token
      this.tokenExpiry = new Date(Date.now() + response!.data.expires_in * 1000)
      return this.accessToken
    } catch (error) {
      console.error('Failed to get Keycloak access token:', error)
      throw error
    }
  }

  async getHeaders(): Promise<any> {
    const token = await this.getAccessToken()
    return {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json',
    }
  }

  // User Management
  async listUsers(params?: any) {
    try {
      const headers = await this.getHeaders()
      const response = await this.httpService
        .get(
          `${this.keycloakUrl}/admin/realms/${this.realm}/users`,
          { headers, params: params || { max: 100 } },
        )
        .toPromise()
      return response!.data
    } catch (error: any) {
      console.error('Failed to list users:', error.message)
      console.error('Keycloak URL:', this.keycloakUrl)
      console.error('Realm:', this.realm)
      if (error.response) {
        console.error('Response status:', error.response.status)
        console.error('Response data:', error.response.data)
      }
      throw error
    }
  }

  async createUser(userData: {
    email: string
    firstName?: string
    lastName?: string
    enabled?: boolean
    emailVerified?: boolean
  }) {
    try {
      const headers = await this.getHeaders()
      await this.httpService
        .post(
          `${this.keycloakUrl}/admin/realms/${this.realm}/users`,
          {
            email: userData.email,
            firstName: userData.firstName || '',
            lastName: userData.lastName || '',
            enabled: userData.enabled ?? true,
            emailVerified: userData.emailVerified ?? false,
            username: userData.email,
          },
          { headers },
        )
        .toPromise()
      return { success: true }
    } catch (error) {
      console.error('Failed to create user:', error)
      throw error
    }
  }

  async getUser(userId: string) {
    try {
      const headers = await this.getHeaders()
      const response = await this.httpService
        .get(`${this.keycloakUrl}/admin/realms/${this.realm}/users/${userId}`, { headers })
        .toPromise()
      return response!.data
    } catch (error) {
      console.error('Failed to get user:', error)
      throw error
    }
  }

  async updateUser(userId: string, userData: any) {
    try {
      const headers = await this.getHeaders()
      await this.httpService
        .put(
          `${this.keycloakUrl}/admin/realms/${this.realm}/users/${userId}`,
          userData,
          { headers },
        )
        .toPromise()
      return { success: true }
    } catch (error) {
      console.error('Failed to update user:', error)
      throw error
    }
  }

  async disableUser(userId: string) {
    return this.updateUser(userId, { enabled: false })
  }

  async enableUser(userId: string) {
    return this.updateUser(userId, { enabled: true })
  }

  async deleteUser(userId: string) {
    try {
      const headers = await this.getHeaders()
      await this.httpService
        .delete(`${this.keycloakUrl}/admin/realms/${this.realm}/users/${userId}`, { headers })
        .toPromise()
      return { success: true }
    } catch (error) {
      console.error('Failed to delete user:', error)
      throw error
    }
  }

  // Password Management
  async resetPassword(userId: string, newPassword: string, temporary: boolean = false) {
    try {
      const headers = await this.getHeaders()
      await this.httpService
        .put(
          `${this.keycloakUrl}/admin/realms/${this.realm}/users/${userId}/reset-password`,
          {
            type: 'password',
            value: newPassword,
            temporary,
          },
          { headers },
        )
        .toPromise()
      return { success: true }
    } catch (error) {
      console.error('Failed to reset password:', error)
      throw error
    }
  }

  // Roles Management
  async listRoles() {
    try {
      const headers = await this.getHeaders()
      const response = await this.httpService
        .get(`${this.keycloakUrl}/admin/realms/${this.realm}/roles`, { headers })
        .toPromise()
      return response!.data
    } catch (error) {
      console.error('Failed to list roles:', error)
      throw error
    }
  }

  async createRole(roleData: { name: string; description?: string }) {
    try {
      const headers = await this.getHeaders()
      await this.httpService
        .post(
          `${this.keycloakUrl}/admin/realms/${this.realm}/roles`,
          roleData,
          { headers },
        )
        .toPromise()
      return { success: true }
    } catch (error) {
      console.error('Failed to create role:', error)
      throw error
    }
  }

  async deleteRole(roleId: string) {
    try {
      const headers = await this.getHeaders()
      await this.httpService
        .delete(`${this.keycloakUrl}/admin/realms/${this.realm}/roles/${roleId}`, { headers })
        .toPromise()
      return { success: true }
    } catch (error) {
      console.error('Failed to delete role:', error)
      throw error
    }
  }

  async assignRoleToUser(userId: string, roleId: string, roleName: string) {
    try {
      const headers = await this.getHeaders()
      await this.httpService
        .post(
          `${this.keycloakUrl}/admin/realms/${this.realm}/users/${userId}/role-mappings/realm`,
          [{ id: roleId, name: roleName }],
          { headers },
        )
        .toPromise()
      return { success: true }
    } catch (error) {
      console.error('Failed to assign role:', error)
      throw error
    }
  }

  async removeRoleFromUser(userId: string, roleId: string, roleName: string) {
    try {
      const headers = await this.getHeaders()
      await this.httpService
        .delete(
          `${this.keycloakUrl}/admin/realms/${this.realm}/users/${userId}/role-mappings/realm`,
          {
            headers,
            data: [{ id: roleId, name: roleName }],
          },
        )
        .toPromise()
      return { success: true }
    } catch (error) {
      console.error('Failed to remove role:', error)
      throw error
    }
  }

  // Events
  async listAuthEvents(params?: any) {
    try {
      const headers = await this.getHeaders()
      const response = await this.httpService
        .get(`${this.keycloakUrl}/admin/realms/${this.realm}/events`, {
          headers,
          params: params || { max: 100 },
        })
        .toPromise()
      return response!.data
    } catch (error) {
      console.error('Failed to list events:', error)
      throw error
    }
  }
}
