import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { ConfigOptionsController } from './config-options.controller';
import { ConfigOptionsService } from './config-options.service';
import { StoryWorld } from './entities/story-world.entity';
import { NarrativeTone } from './entities/narrative-tone.entity';
import { StoryValue } from './entities/story-value.entity';
import { StoryCharacter } from './entities/story-character.entity';

@Module({
  imports: [TypeOrmModule.forFeature([StoryWorld, NarrativeTone, StoryValue, StoryCharacter])],
  controllers: [ConfigOptionsController],
  providers: [ConfigOptionsService],
  exports: [ConfigOptionsService],
})
export class ConfigOptionsModule {}
