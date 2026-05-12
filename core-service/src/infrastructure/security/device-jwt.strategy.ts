import { Injectable } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { PassportStrategy } from '@nestjs/passport';
import { ExtractJwt, Strategy } from 'passport-jwt';

export interface DeviceJwtPayload {
  deviceId: string;
  childId: string;
  parentId: string;
}

@Injectable()
export class DeviceJwtStrategy extends PassportStrategy(Strategy, 'device-jwt') {
  constructor(private readonly configService: ConfigService) {
    super({
      jwtFromRequest: ExtractJwt.fromAuthHeaderAsBearerToken(),
      secretOrKey: configService.getOrThrow<string>('DEVICE_JWT_SECRET'),
      algorithms: ['HS256'],
    });
  }

  validate(payload: DeviceJwtPayload): DeviceJwtPayload {
    return {
      deviceId: payload.deviceId,
      childId: payload.childId,
      parentId: payload.parentId,
    };
  }
}
