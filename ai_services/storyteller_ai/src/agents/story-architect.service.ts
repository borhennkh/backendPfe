import { Injectable, Logger } from '@nestjs/common';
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
  // New variety fields (preferred when present)
  story_world?: string;
  narrative_tone?: string;
  selected_characters?: string[];
  story_mood?: string;
  // Legacy fields
  theme: string;
  selected_species: string[];
  character_count: number;
  value_focus: string;
  age_group: string;
}

@Injectable()
export class StoryArchitectService {
  private readonly logger = new Logger(StoryArchitectService.name);

  constructor(private aiService: AiService) {}

  async createBlueprint(input: ArchitectInput): Promise<StoryBlueprint> {
    this.logger.log(`Creating story blueprint for theme: ${input.theme}`);

    const system = `You are a children's story architect. Design a flexible 5-beat story structure that teaches a moral value.
The 5 beats must follow this exact order: encounter, obstacle, choice, consequence, resolution.

CRITICAL RULE FOR BEAT SUMMARIES:
Beat summaries must describe the EMOTIONAL ARC and SITUATION TYPE only — never a specific plot outcome.
The child will make choices that determine what actually happens. Your summaries must work regardless of what the child decides.
BAD summary: "Zara helps the rabbit and they become best friends" (prescribes an outcome)
GOOD summary: "A moment of connection or conflict arises, and feelings of uncertainty fill the air" (emotion + situation, outcome-neutral)

Always respond with valid JSON matching the schema exactly.`;

    const characters = input.selected_characters?.length
      ? input.selected_characters
      : input.selected_species;

    const world = input.story_world ?? input.theme;
    const tone  = input.narrative_tone ?? input.theme;
    const mood  = input.story_mood ?? 'Adventurous & Exciting';

    const user = `Create a story blueprint with:
- Story World (where it happens): ${world}
- Narrative Tone (emotional texture): ${tone}
- Story Mood: ${mood}
- Characters available: ${characters.join(', ')}
- Number of characters: ${input.character_count}
- Moral value to teach: ${input.value_focus}
- Target age group: ${input.age_group} years

Return JSON:
{
  "title": "story title",
  "characters": [{ "name": "...", "species": "...", "role": "protagonist|supporting", "traits": ["..."] }],
  "setting": "brief setting description",
  "moral_arc": "one sentence describing the moral journey",
  "beat_plans": [
    { "beat_number": 1, "beat_type": "encounter", "summary": "emotion/situation description (outcome-neutral)", "emotional_tone": "..." },
    { "beat_number": 2, "beat_type": "obstacle", "summary": "emotion/situation description (outcome-neutral)", "emotional_tone": "..." },
    { "beat_number": 3, "beat_type": "choice", "summary": "emotion/situation description (outcome-neutral)", "emotional_tone": "..." },
    { "beat_number": 4, "beat_type": "consequence", "summary": "emotion/situation description (outcome-neutral)", "emotional_tone": "..." },
    { "beat_number": 5, "beat_type": "resolution", "summary": "emotion/situation description (outcome-neutral)", "emotional_tone": "..." }
  ]
}`;

    return this.aiService.chat(system, user, true) as Promise<StoryBlueprint>;
  }
}
