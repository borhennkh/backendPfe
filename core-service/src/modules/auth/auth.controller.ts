import { Body, Controller, HttpCode, HttpStatus, Post } from '@nestjs/common';
import { RegisterParentDto } from '../../common/dto/register-parent.dto';
import { RegisterParentUseCase } from '../../application/use-cases/register-parent.use-case';

@Controller('auth')
export class AuthController {
  constructor(private readonly registerParentUseCase: RegisterParentUseCase) {}

  /**
   * POST /auth/register
   *
   * Server-side parent registration. The mobile client only sends the
   * registration form payload — the Keycloak admin credentials and admin-API
   * call chain are held server-side and never reach the client.
   */
  @Post('register')
  @HttpCode(HttpStatus.CREATED)
  async register(@Body() dto: RegisterParentDto) {
    const result = await this.registerParentUseCase.execute({
      firstName: dto.firstName,
      lastName:  dto.lastName,
      email:     dto.email,
      password:  dto.password,
    });
    return {
      success:        true,
      keycloakUserId: result.keycloakUserId,
    };
  }
}
