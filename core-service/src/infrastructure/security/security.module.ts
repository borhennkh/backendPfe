import { Module } from '@nestjs/common';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { JwtModule } from '@nestjs/jwt';
import { PassportModule } from '@nestjs/passport';
import { TokenService } from './token.service';
import { DeviceJwtStrategy } from './device-jwt.strategy';
import { DeviceAuthGuard } from './device-auth.guard';
import { CryptoService } from './crypto.service';

@Module({
  imports: [
    PassportModule,
    JwtModule.registerAsync({
      imports: [ConfigModule],
      inject: [ConfigService],
      useFactory: (config: ConfigService) => ({
        secret: config.getOrThrow<string>('DEVICE_JWT_SECRET'),
        signOptions: {
          algorithm: 'HS256',
        },
      }),
    }),
  ],
  providers: [TokenService, DeviceJwtStrategy, DeviceAuthGuard, CryptoService],
  exports: [TokenService, DeviceAuthGuard, CryptoService],
})
export class SecurityModule {}
