import { AiService } from '../ai/ai.service';
import { CharacterBlueprint, BeatPlan } from './story-architect.service';
import { CharacterInfo } from '../world-state/entities/world-state.entity';
export interface NarrativeInput {
    beat_plan: BeatPlan;
    characters: CharacterBlueprint[] | CharacterInfo[];
    setting: string;
    plot_so_far: string;
    child_choices: string[];
    value_focus: string;
    age_group: string;
}
export interface NarrativeOutput {
    narrative_text: string;
    choice_prompt: string;
    choice_options: string[];
}
export declare class NarrativeWriterService {
    private aiService;
    private readonly logger;
    constructor(aiService: AiService);
    writeBeat(input: NarrativeInput): Promise<NarrativeOutput>;
}
