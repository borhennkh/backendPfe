import { Controller, Get, Post, Put, Delete, Param, Body, Query, UseGuards } from '@nestjs/common'
import { KeycloakAdminService } from './keycloak-admin.service'

// TODO: Create and use AdminGuard instead of public endpoints
// import { AdminGuard } from '../../guards/admin.guard'

@Controller('admin/keycloak')
// @UseGuards(AdminGuard)
export class KeycloakAdminController {
  constructor(private keycloakAdminService: KeycloakAdminService) {}

  // User Management
  @Get('users')
  async listUsers(@Query('max') max: number = 100) {
    return this.keycloakAdminService.listUsers({ max })
  }

  @Post('users')
  async createUser(@Body() userData: any) {
    await this.keycloakAdminService.createUser(userData)
    return { success: true }
  }

  @Get('users/:userId')
  async getUser(@Param('userId') userId: string) {
    return this.keycloakAdminService.getUser(userId)
  }

  @Put('users/:userId')
  async updateUser(@Param('userId') userId: string, @Body() userData: any) {
    return this.keycloakAdminService.updateUser(userId, userData)
  }

  @Put('users/:userId/disable')
  async disableUser(@Param('userId') userId: string) {
    return this.keycloakAdminService.disableUser(userId)
  }

  @Put('users/:userId/enable')
  async enableUser(@Param('userId') userId: string) {
    return this.keycloakAdminService.enableUser(userId)
  }

  // Password Management
  @Post('users/:userId/reset-password')
  async resetPassword(@Param('userId') userId: string, @Body() { newPassword }: any) {
    return this.keycloakAdminService.resetPassword(userId, newPassword)
  }

  @Post('users/:userId/set-password-temporary')
  async setPasswordTemporary(@Param('userId') userId: string, @Body() { newPassword }: any) {
    return this.keycloakAdminService.resetPassword(userId, newPassword, true)
  }

  // Roles Management
  @Get('roles')
  async listRoles() {
    return this.keycloakAdminService.listRoles()
  }

  @Post('roles')
  async createRole(@Body() roleData: any) {
    await this.keycloakAdminService.createRole(roleData)
    return { success: true }
  }

  @Delete('roles/:roleId')
  async deleteRole(@Param('roleId') roleId: string) {
    return this.keycloakAdminService.deleteRole(roleId)
  }

  @Post('users/:userId/roles/:roleId')
  async assignRoleToUser(
    @Param('userId') userId: string,
    @Param('roleId') roleId: string,
    @Body() { roleName }: any,
  ) {
    return this.keycloakAdminService.assignRoleToUser(userId, roleId, roleName)
  }

  @Delete('users/:userId/roles/:roleId')
  async removeRoleFromUser(
    @Param('userId') userId: string,
    @Param('roleId') roleId: string,
    @Body() { roleName }: any,
  ) {
    return this.keycloakAdminService.removeRoleFromUser(userId, roleId, roleName)
  }

  // Events
  @Get('events')
  async listAuthEvents(@Query('max') max: number = 100) {
    return this.keycloakAdminService.listAuthEvents({ max })
  }
}
