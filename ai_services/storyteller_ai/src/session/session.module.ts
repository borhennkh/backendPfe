import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { StorySession } from './entities/story-session.entity';

@Module({
  imports: [TypeOrmModule.forFeature([StorySession])],
  exports: [TypeOrmModule],
})
export class SessionModule {}
