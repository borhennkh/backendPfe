import { AiService } from '../ai/ai.service';
import { CharacterInfo } from '../world-state/entities/world-state.entity';
export interface MemoryKeeperInput {
    beat_number: number;
    beat_type: string;
    narrative_text: string;
    choice_made: string;
    current_plot_so_far: string;
    current_moral_lessons: string[];
    current_child_choices: string[];
    characters: CharacterInfo[];
    value_focus: string;
}
export interface MemoryKeeperOutput {
    plot_so_far: string;
    moral_lessons: string[];
    child_choices: string[];
}
export declare class MemoryKeeperService {
    private aiService;
    private readonly logger;
    constructor(aiService: AiService);
    updateState(input: MemoryKeeperInput): Promise<MemoryKeeperOutput>;
}
