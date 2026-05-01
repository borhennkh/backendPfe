import { Injectable, Logger } from '@nestjs/common';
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

const AGE_GUIDELINES: Record<string, string> = {
  '4-6': 'Use very simple words (max 2 syllables preferred). Very short sentences (5-8 words). Concrete, vivid imagery. No abstract concepts.',
  '7-9': 'Use clear language. Sentences up to 12 words. Simple cause-and-effect. Can introduce mild moral dilemmas.',
  '10-12': 'Normal vocabulary. Compound sentences okay. Can explore nuanced emotions and moral complexity.',
};

@Injectable()
export class ChildAdapterService {
  private readonly logger = new Logger(ChildAdapterService.name);

  constructor(private aiService: AiService) {}

  async adapt(input: ChildAdapterInput): Promise<ChildAdapterOutput> {
    this.logger.log(`Adapting content for age group: ${input.age_group}`);

    const guideline = AGE_GUIDELINES[input.age_group] ?? AGE_GUIDELINES['7-9'];

    const system = `You are a child language specialist. Rewrite story content to match a child's reading level.
${guideline}
Keep the meaning and story events identical — only adjust language complexity. Always respond with valid JSON.`;

    const user = `Adapt this content for a ${input.age_group} year old:

Narrative: "${input.narrative_text}"
Choice question: "${input.choice_prompt}"
Options: ${JSON.stringify(input.choice_options)}

Return JSON:
{
  "narrative_text": "adapted narrative",
  "choice_prompt": "adapted question",
  "choice_options": ["adapted option A", "adapted option B"]
}`;

    return this.aiService.chat(system, user, true) as Promise<ChildAdapterOutput>;
  }
}
