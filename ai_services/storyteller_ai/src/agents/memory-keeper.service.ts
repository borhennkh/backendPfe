import { Injectable, Logger } from '@nestjs/common';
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

@Injectable()
export class MemoryKeeperService {
  private readonly logger = new Logger(MemoryKeeperService.name);

  constructor(private aiService: AiService) {}

  async updateState(input: MemoryKeeperInput): Promise<MemoryKeeperOutput> {
    this.logger.log(`Updating world state after beat ${input.beat_number}`);

    // Always append the choice to child_choices
    const updated_child_choices = input.choice_made
      ? [...input.current_child_choices, `Beat ${input.beat_number}: ${input.choice_made}`]
      : [...input.current_child_choices];

    const system = `You are a story memory manager. Update the accumulated story context after each beat.
Keep plot_so_far concise (2-3 sentences max). Extract moral lessons demonstrated so far.
Always respond with valid JSON.`;

    const user = `Update story context after beat ${input.beat_number} (${input.beat_type}).

What happened: "${input.narrative_text.slice(0, 300)}"
Child chose: "${input.choice_made || 'final beat — no choice'}"
Previous plot summary: "${input.current_plot_so_far || 'none'}"
Previous moral lessons: ${JSON.stringify(input.current_moral_lessons)}
Value being taught: ${input.value_focus}

Return JSON:
{
  "plot_so_far": "updated 2-3 sentence plot summary including this beat",
  "moral_lessons": ["list of moral lessons demonstrated so far (max 3, build on previous list)"]
}`;

    const result = await this.aiService.chat(system, user, true) as {
      plot_so_far: string;
      moral_lessons: string[];
    };

    return {
      plot_so_far: result.plot_so_far,
      moral_lessons: result.moral_lessons,
      child_choices: updated_child_choices,
    };
  }
}
