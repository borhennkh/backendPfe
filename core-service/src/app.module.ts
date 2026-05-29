import { Module } from '@nestjs/common';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { TypeOrmModule } from '@nestjs/typeorm';
import { LoggerModule } from 'nestjs-pino';
import { validationSchema } from './infrastructure/config/app.config';
import { ParentOrmEntity } from './infrastructure/persistence/orm-entities/parent.orm-entity';
import { ChildOrmEntity } from './infrastructure/persistence/orm-entities/child.orm-entity';
import { DeviceOrmEntity } from './infrastructure/persistence/orm-entities/device.orm-entity';
import { PairingSessionOrmEntity } from './infrastructure/persistence/orm-entities/pairing-session.orm-entity';
import { AuthModule } from './modules/auth/auth.module';
import { ParentModule } from './modules/parent/parent.module';
import { HealthModule } from './modules/health/health.module';
import { DeviceModule } from './modules/device/device.module';
import { PairingModule } from './modules/pairing/pairing.module';
import { BondingModule } from './modules/bonding/bonding.module';
import { SecurityModule } from './infrastructure/security/security.module';
import { AdminModule } from './modules/admin/admin.module';

@Module({
  imports: [
    // ── Config ────────────────────────────────────────────────────────────────
    // Application FAILS at startup if any required env variable is absent.
    ConfigModule.forRoot({
      isGlobal: true,
      validationSchema,
      validationOptions: {
        allowUnknown: true,
        abortEarly: false,
      },
    }),

    // ── Structured JSON logging ───────────────────────────────────────────────
    LoggerModule.forRoot({
      pinoHttp: {
        autoLogging: true,
        redact: ['req.headers.authorization'],
        transport:
          process.env.NODE_ENV !== 'production'
            ? { target: 'pino-pretty', options: { colorize: true } }
            : undefined,
        customProps: (_req: unknown, _res: unknown) => ({
          context: 'HTTP',
        }),
      },
    }),

    // ── Database ──────────────────────────────────────────────────────────────
    // synchronize is explicitly false — schema is managed via migrations only.
    TypeOrmModule.forRootAsync({
      imports: [ConfigModule],
      inject: [ConfigService],
      useFactory: (config: ConfigService) => ({
        type: 'postgres' as const,
        host: config.getOrThrow<string>('DB_HOST'),
        port: config.getOrThrow<number>('DB_PORT'),
        username: config.getOrThrow<string>('DB_USER'),
        password: config.getOrThrow<string>('DB_PASSWORD'),
        database: config.getOrThrow<string>('DB_NAME'),
        entities: [ParentOrmEntity, ChildOrmEntity, DeviceOrmEntity, PairingSessionOrmEntity],
        migrations: [__dirname + '/migrations/**/*.js'],
        synchronize: false,
        migrationsRun: true,
        logging: config.get<string>('NODE_ENV') !== 'production',
        extra: {
          max: 20,
          min: 2,
          idleTimeoutMillis: 30_000,
          connectionTimeoutMillis: 5_000,
        },
      }),
    }),

    // ── Feature modules ───────────────────────────────────────────────────────
    AuthModule,
    SecurityModule,
    ParentModule,
    DeviceModule,
    PairingModule,
    BondingModule,
    HealthModule,
    AdminModule,
  ],
})
export class AppModule {}