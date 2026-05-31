import { Injectable, UnauthorizedException } from '@nestjs/common'
import { JwtService } from '@nestjs/jwt'
import { ConfigService } from '@nestjs/config'

@Injectable()
export class AdminAuthService {
  constructor(
    private jwtService: JwtService,
    private configService: ConfigService,
  ) {}

  async validateAdminLogin(email: string, password: string) {
    // TODO: Implement admin user validation against database or Keycloak
    // For now, using environment variables
    const adminEmail = this.configService.get('ADMIN_EMAIL') || 'admin@example.com'
    const adminPassword = this.configService.get('ADMIN_PASSWORD') || 'admin'

    if (email === adminEmail && password === adminPassword) {
      return { email, role: 'admin' }
    }

    throw new UnauthorizedException('Invalid credentials')
  }

  generateAdminToken(admin: any) {
    return this.jwtService.sign(
      {
        email: admin.email,
        role: 'admin',
        sub: admin.email,
      },
      {
        expiresIn: '24h',
        secret: this.configService.get('ADMIN_JWT_SECRET') || 'admin-secret-key',
      },
    )
  }

  async login(email: string, password: string) {
    const admin = await this.validateAdminLogin(email, password)
    return {
      token: this.generateAdminToken(admin),
      admin: {
        email: admin.email,
        role: admin.role,
      },
    }
  }
}
