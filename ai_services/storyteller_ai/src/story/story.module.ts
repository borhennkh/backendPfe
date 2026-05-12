import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { StoryController } from './story.controller';
import { StoryService } from './story.service';
import { GeneratedStory } from './entities/generated-story.entity';
import { AiModule } from '../ai/ai.module';
import { SafetyModule } from '../safety/safety.module';

@Module({
  imports: [TypeOrmModule.forFeature([GeneratedStory]), AiModule, SafetyModule],
  controllers: [StoryController],
  providers: [StoryService],
  exports: [StoryService]
})
export class StoryModule {}
