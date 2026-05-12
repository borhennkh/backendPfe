import { AiService } from '../ai/ai.service';
export interface SafetyInput {
    narrative_text: string;
    choice_prompt: string;
    image_prompt: string;
    age_group: string;
}
export interface SafetyOutput {
    safe: boolean;
    issues: string[];
    fixed_narrative: string;
    fixed_choice_prompt: string;
    fixed_image_prompt: string;
}
export declare class SafetyGuardianService {
    private aiService;
    private readonly logger;
    constructor(aiService: AiService);
    review(input: SafetyInput): Promise<SafetyOutput>;
}
