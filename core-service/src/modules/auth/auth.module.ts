import { Module } from '@nestjs/common';
import { PassportModule } from '@nestjs/passport';
import { JwtStrategy } from '../../infrastructure/auth/jwt.strategy';
import { JwtAuthGuard } from '../../infrastructure/auth/jwt-auth.guard';
import { AuthController } from './auth.controller';
import { RegisterParentUseCase } from '../../application/use-cases/register-parent.use-case';
import { KeycloakModule } from '../../infrastructure/keycloak/keycloak.module';

@Module({
  imports: [
    PassportModule.register({ defaultStrategy: 'jwt' }),
    KeycloakModule,
  ],
  controllers: [AuthController],
  providers: [JwtStrategy, JwtAuthGuard, RegisterParentUseCase],
  exports: [PassportModule, JwtAuthGuard],
})
export class AuthModule {}
