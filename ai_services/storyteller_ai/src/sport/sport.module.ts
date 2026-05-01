import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { SportProfile } from './entities/sport-profile.entity';
import { SportSession } from './entities/sport-session.entity';
import { SportService } from './sport.service';
import { SportController } from './sport.controller';
import { ParentDailyConfig } from '../config/entities/parent-daily-config.entity';
import { StorySession } from '../session/entities/story-session.entity';

@Module({
  imports: [
    TypeOrmModule.forFeature([SportProfile, SportSession, ParentDailyConfig, StorySession]),
  ],
  controllers: [SportController],
  providers: [SportService],
})
export class SportModule {}
