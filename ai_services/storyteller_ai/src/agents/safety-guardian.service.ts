import { Injectable, Logger } from '@nestjs/common';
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

@Injectable()
export class SafetyGuardianService {
  private readonly logger = new Logger(SafetyGuardianService.name);

  constructor(private aiService: AiService) {}

  async review(input: SafetyInput): Promise<SafetyOutput> {
    this.logger.log('Running safety review...');

    const system = `You are a child safety reviewer for a kids' story app.
Review content for children aged ${input.age_group} years.
Flag and fix: violence, fear, scary imagery, adult themes, inappropriate language, or anything unsuitable for children.
If content is safe, return it unchanged. Always respond with valid JSON.`;

    const user = `Review this content for safety:

Narrative text: "${input.narrative_text}"
Choice prompt: "${input.choice_prompt}"
Image prompt: "${input.image_prompt}"

Return JSON:
{
  "safe": true/false,
  "issues": ["list of issues found, empty array if none"],
  "fixed_narrative": "safe version of narrative (unchanged if already safe)",
  "fixed_choice_prompt": "safe version of choice prompt (unchanged if already safe)",
  "fixed_image_prompt": "safe version of image prompt (unchanged if already safe)"
}`;

    return this.aiService.chat(system, user, true) as Promise<SafetyOutput>;
  }
}
