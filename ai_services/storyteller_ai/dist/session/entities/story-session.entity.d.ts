import { ParentDailyConfig } from '../../config/entities/parent-daily-config.entity';
import { WorldState } from '../../world-state/entities/world-state.entity';
export interface BeatData {
    beat_number: number;
    beat_type: 'encounter' | 'obstacle' | 'choice' | 'consequence' | 'resolution';
    narrative_text: string;
    choice_prompt: string;
    scene_image_b64: string;
    choice_made: string | null;
    choice_timestamp: string | null;
}
export declare class StorySession {
    id: string;
    config_id: string;
    child_id: string;
    age_group: string;
    status: string;
    current_beat: number;
    beats: BeatData[];
    config: ParentDailyConfig;
    world_state: WorldState;
    created_at: Date;
    completed_at: Date;
}
