import { Module } from '@nestjs/common';
import { ConfigModule as NestConfigModule } from '@nestjs/config';
import { TypeOrmModule } from '@nestjs/typeorm';
import { AppController } from './app.controller';
import { AppService } from './app.service';
import { SceneModule } from './scene/scene.module';
import { SafetyModule } from './safety/safety.module';
import { ConfigModule } from './config/config.module';
import { ReflectionModule } from './reflection/reflection.module';
import { StoryModule } from './story/story.module';
import { AiModule } from './ai/ai.module';
import { SessionModule } from './session/session.module';
import { WorldStateModule } from './world-state/world-state.module';
import { AgentsModule } from './agents/agents.module';
import { OrchestratorModule } from './orchestrator/orchestrator.module';
import { SportModule } from './sport/sport.module';
import { ConfigOptionsModule } from './config-options/config-options.module';

@Module({
  imports: [
    NestConfigModule.forRoot({ isGlobal: true }),
    TypeOrmModule.forRoot({
      type: 'postgres',
      host: process.env.DB_HOST || 'localhost',
      port: Number(process.env.DB_PORT) || 5434,
      username: process.env.DB_USER || 'admin',
      password: process.env.DB_PASSWORD || 'admin',
      database: process.env.DB_NAME || 'storytellerdb',
      autoLoadEntities: true,
      synchronize: true, // Auto-create tables for dev
    }),
    SceneModule,
    SafetyModule,
    ConfigModule,
    ReflectionModule,
    StoryModule,
    AiModule,
    SessionModule,
    WorldStateModule,
    AgentsModule,
    OrchestratorModule,
    SportModule,
    ConfigOptionsModule,
  ],
  controllers: [AppController],
  providers: [AppService],
})
export class AppModule {}
