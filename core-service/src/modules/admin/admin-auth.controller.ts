import { Controller, Post, Body } from '@nestjs/common'
import { AdminAuthService } from './admin-auth.service'

@Controller('admin/auth')
export class AdminAuthController {
  constructor(private adminAuthService: AdminAuthService) {}

  @Post('login')
  async login(@Body() { email, password }: { email: string; password: string }) {
    return this.adminAuthService.login(email, password)
  }
}
