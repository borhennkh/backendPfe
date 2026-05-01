import { AiService } from '../ai/ai.service';
import { CharacterBlueprint } from './story-architect.service';
import { CharacterInfo } from '../world-state/entities/world-state.entity';
export interface SceneDirectorInput {
    beat_type: 'encounter' | 'obstacle' | 'choice' | 'consequence' | 'resolution';
    characters: CharacterBlueprint[] | CharacterInfo[];
    setting: string;
    narrative_text: string;
    emotional_tone: string;
}
export interface SceneDirectorOutput {
    scene_image_b64: string;
    image_prompt: string;
}
export declare class SceneDirectorService {
    private aiService;
    private readonly logger;
    constructor(aiService: AiService);
    generateScene(input: SceneDirectorInput): Promise<SceneDirectorOutput>;
    private buildImagePrompt;
    private loadScribbleTemplate;
}
