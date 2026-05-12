import { AiService } from '../ai/ai.service';
export interface ChildAdapterInput {
    narrative_text: string;
    choice_prompt: string;
    choice_options: string[];
    age_group: string;
}
export interface ChildAdapterOutput {
    narrative_text: string;
    choice_prompt: string;
    choice_options: string[];
}
export declare class ChildAdapterService {
    private aiService;
    private readonly logger;
    constructor(aiService: AiService);
    adapt(input: ChildAdapterInput): Promise<ChildAdapterOutput>;
}
