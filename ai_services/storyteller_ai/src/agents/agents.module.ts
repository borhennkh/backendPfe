import { Module } from '@nestjs/common';
import { AiModule } from '../ai/ai.module';
import { StoryArchitectService } from './story-architect.service';
import { NarrativeWriterService } from './narrative-writer.service';
import { SceneDirectorService } from './scene-director.service';
import { SafetyGuardianService } from './safety-guardian.service';
import { ChildAdapterService } from './child-adapter.service';
import { MemoryKeeperService } from './memory-keeper.service';

@Module({
  imports: [AiModule],
  providers: [
    StoryArchitectService,
    NarrativeWriterService,
    SceneDirectorService,
    SafetyGuardianService,
    ChildAdapterService,
    MemoryKeeperService,
  ],
  exports: [
    StoryArchitectService,
    NarrativeWriterService,
    SceneDirectorService,
    SafetyGuardianService,
    ChildAdapterService,
    MemoryKeeperService,
  ],
})
export class AgentsModule {}
