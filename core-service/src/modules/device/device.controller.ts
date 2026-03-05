import { Controller, Headers, HttpCode, HttpException, HttpStatus, Post } from '@nestjs/common';
import { RefreshDeviceTokenUseCase } from '../../application/use-cases/refresh-device-token.use-case';

@Controller('device')
export class DeviceController {
  constructor(private readonly refreshDeviceTokenUseCase: RefreshDeviceTokenUseCase) {}

  /**
   * POST /device/refresh
   *
   * Rotates a device refresh token.  No JWT guard — the refresh token itself is
   * the credential.  Token must be supplied as:
   *   Authorization: Bearer <refresh_token>
   *
   * Returns a new access + refresh token pair.  The old refresh token is
   * invalidated immediately (hash is overwritten in the DB inside a transaction).
   */
  @Post('refresh')
  @HttpCode(HttpStatus.OK)
  async refresh(@Headers('authorization') authHeader: string | undefined) {
    const token = this.extractBearer(authHeader);
    const result = await this.refreshDeviceTokenUseCase.execute({
      rawRefreshToken: token,
    });
    return {
      accessToken: result.accessToken,
      refreshToken: result.refreshToken,
    };
  }

  // ── Private helpers ─────────────────────────────────────────────────────────

  private extractBearer(authHeader: string | undefined): string {
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      throw new HttpException(
        { code: 'REFRESH_TOKEN_MISSING', message: 'Authorization: Bearer <token> header is required' },
        HttpStatus.UNAUTHORIZED,
      );
    }
    return authHeader.slice(7).trim();
  }
}
