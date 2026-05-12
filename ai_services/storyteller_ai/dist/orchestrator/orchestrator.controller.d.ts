import { OrchestratorService } from './orchestrator.service';
export declare class OrchestratorController {
    private readonly orchestratorService;
    private readonly logger;
    constructor(orchestratorService: OrchestratorService);
    createSession(body: any): Promise<{
        session_id: string;
        status: string;
        message: string;
    }>;
    getLatestByChild(childId: string): Promise<{
        session: null;
    } | {
        session: {
            session_id: string;
            status: string;
            current_beat: number;
            created_at: Date;
            completed_at: Date;
        };
    }>;
    getSession(id: string): Promise<{
        session_id: string;
        status: string;
        current_beat: number;
        age_group: string;
        total_beats: number;
        completed_at: Date;
        created_at: Date;
    }>;
    getBeat(id: string, beatNumber: number): Promise<import("../session/entities/story-session.entity").BeatData>;
    submitChoice(id: string, beatNumber: number, body: any): Promise<{
        recorded: boolean;
        completed: boolean;
        next_beat_number: number | null;
        next_beat: import("../session/entities/story-session.entity").BeatData | null;
    }>;
    getWorldState(id: string): Promise<import("../world-state/entities/world-state.entity").WorldState>;
}
