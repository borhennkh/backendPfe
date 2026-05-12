import { AiService } from '../ai/ai.service';
export interface CharacterBlueprint {
    name: string;
    species: string;
    role: 'protagonist' | 'supporting';
    traits: string[];
}
export interface BeatPlan {
    beat_number: number;
    beat_type: 'encounter' | 'obstacle' | 'choice' | 'consequence' | 'resolution';
    summary: string;
    emotional_tone: string;
}
export interface StoryBlueprint {
    title: string;
    characters: CharacterBlueprint[];
    setting: string;
    moral_arc: string;
    beat_plans: BeatPlan[];
}
export interface ArchitectInput {
    theme: string;
    selected_species: string[];
    character_count: number;
    value_focus: string;
    age_group: string;
}
export declare class StoryArchitectService {
    private aiService;
    private readonly logger;
    constructor(aiService: AiService);
    createBlueprint(input: ArchitectInput): Promise<StoryBlueprint>;
}
