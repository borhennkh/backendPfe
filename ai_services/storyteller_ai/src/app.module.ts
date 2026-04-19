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
    AiModule
  ],
  controllers: [AppController],
  providers: [AppService],
})
export class AppModule {}
