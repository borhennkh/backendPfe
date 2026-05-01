import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { StorySession } from '../session/entities/story-session.entity';
import { WorldState } from '../world-state/entities/world-state.entity';
import { AgentsModule } from '../agents/agents.module';
import { OrchestratorService } from './orchestrator.service';
import { OrchestratorController } from './orchestrator.controller';
import { LangGraphClientService } from './langgraph-client.service';

@Module({
  imports: [
    TypeOrmModule.forFeature([StorySession, WorldState]),
    AgentsModule,
  ],
  controllers: [OrchestratorController],
  providers: [OrchestratorService, LangGraphClientService],
  exports: [OrchestratorService],
})
export class OrchestratorModule {}
