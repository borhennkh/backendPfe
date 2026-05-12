import { Repository } from 'typeorm';
import { StorySession, BeatData } from '../session/entities/story-session.entity';
import { WorldState } from '../world-state/entities/world-state.entity';
import { StoryArchitectService } from '../agents/story-architect.service';
import { NarrativeWriterService } from '../agents/narrative-writer.service';
import { SceneDirectorService } from '../agents/scene-director.service';
import { SafetyGuardianService } from '../agents/safety-guardian.service';
import { ChildAdapterService } from '../agents/child-adapter.service';
import { MemoryKeeperService } from '../agents/memory-keeper.service';
export interface CreateSessionInput {
    config_id: string;
    child_id: string;
    theme: string;
    selected_species: string[];
    character_count: number;
    value_focus: string;
    age_group: string;
}
export declare class OrchestratorService {
    private sessionRepo;
    private worldStateRepo;
    private storyArchitect;
    private narrativeWriter;
    private sceneDirector;
    private safetyGuardian;
    private childAdapter;
    private memoryKeeper;
    private readonly logger;
    constructor(sessionRepo: Repository<StorySession>, worldStateRepo: Repository<WorldState>, storyArchitect: StoryArchitectService, narrativeWriter: NarrativeWriterService, sceneDirector: SceneDirectorService, safetyGuardian: SafetyGuardianService, childAdapter: ChildAdapterService, memoryKeeper: MemoryKeeperService);
    startSession(input: CreateSessionInput): Promise<StorySession>;
    private runGeneration;
    submitChoice(sessionId: string, beatNumber: number, choice: string): Promise<{
        completed: boolean;
        next_beat: BeatData | null;
    }>;
    getSession(sessionId: string): Promise<StorySession>;
    getBeat(sessionId: string, beatNumber: number): Promise<BeatData>;
    getWorldState(sessionId: string): Promise<WorldState>;
    getLatestSessionByChild(childId: string): Promise<StorySession | null>;
    private generateOneBeat;
}
