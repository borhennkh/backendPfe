import { Injectable } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { JwtService, JwtSignOptions } from '@nestjs/jwt';

export interface DeviceAccessTokenPayload {
  deviceId: string;
  childId: string;
  parentId: string;
}

export interface DeviceRefreshTokenPayload {
  deviceId: string;
}

@Injectable()
export class TokenService {
  constructor(
    private readonly jwtService: JwtService,
    private readonly configService: ConfigService,
  ) {}

  signDeviceAccessToken(payload: DeviceAccessTokenPayload): string {
    const options: JwtSignOptions = {
      expiresIn: this.configService.getOrThrow<string>(
        'DEVICE_ACCESS_TOKEN_TTL',
      ) as JwtSignOptions['expiresIn'],
    };
    return this.jwtService.sign(payload, options);
  }

  signDeviceRefreshToken(payload: DeviceRefreshTokenPayload): string {
    const options: JwtSignOptions = {
      expiresIn: this.configService.getOrThrow<string>(
        'DEVICE_REFRESH_TOKEN_TTL',
      ) as JwtSignOptions['expiresIn'],
    };
    return this.jwtService.sign(payload, options);
  }

  verifyDeviceToken(token: string): Record<string, unknown> {
    return this.jwtService.verify<Record<string, unknown>>(token);
  }
}
