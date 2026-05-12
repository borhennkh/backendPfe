import { StorySession } from '../../session/entities/story-session.entity';
export interface CharacterInfo {
    name: string;
    species: string;
    role: 'protagonist' | 'supporting';
    traits: string[];
}
export declare class WorldState {
    id: string;
    session_id: string;
    theme: string;
    characters: CharacterInfo[];
    setting: string;
    plot_so_far: string;
    child_choices: string[];
    moral_lessons: string[];
    session: StorySession;
    updated_at: Date;
}
