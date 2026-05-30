import { Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { BeatData } from '../session/entities/story-session.entity';
import { StoryBlueprint } from '../agents/story-architect.service';

export interface GenerateBeatInput {
  beat_plan:     { beat_number: number; beat_type: string; emotional_tone: string; summary: string };
  characters:    any[];
  setting:       string;
  plot_so_far:   string;
  child_choices: string[];
  moral_lessons: string[];
  value_focus:   string;
  age_group:     string;
}

export interface GenerateBeatOutput extends BeatData {
  plot_so_far_after:   string;
  moral_lessons_after: string[];
  child_choices_after: string[];
}

@Injectable()
export class LangGraphClientService {
  private readonly logger = new Logger(LangGraphClientService.name);
  private readonly baseUrl: string;

  constructor(private configService: ConfigService) {
    this.baseUrl = this.configService.get<string>('LANGGRAPH_URL') ?? 'http://localhost:8000';
  }

  async generateBlueprint(input: {
    // New variety fields
    story_world?: string;
    narrative_tone?: string;
    selected_characters?: string[];
    story_mood?: string;
    // Legacy fields (Python service still reads these)
    theme: string;
    selected_species: string[];
    character_count: number;
    value_focus: string;
    age_group: string;
  }): Promise<StoryBlueprint> {
    this.logger.log(`LangGraph: POST /generate-blueprint world=${input.story_world ?? input.theme}`);
    const res = await fetch(`${this.baseUrl}/generate-blueprint`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(input),
      signal: AbortSignal.timeout(30_000),
    });
    if (!res.ok) throw new Error(`LangGraph blueprint failed: ${res.status} ${await res.text()}`);
    return res.json();
  }

  async generateBeat(input: GenerateBeatInput): Promise<GenerateBeatOutput> {
    this.logger.log(`LangGraph: POST /generate-beat beat=${input.beat_plan.beat_number}`);
    const res = await fetch(`${this.baseUrl}/generate-beat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(input),
      signal: AbortSignal.timeout(150_000), // 2.5 min — covers Groq rate-limit waits
    });
    if (!res.ok) throw new Error(`LangGraph beat failed: ${res.status} ${await res.text()}`);
    return res.json();
  }

  async generateDrawingImage(input: {
    sketch_b64: string;
    task_description: string;
    characters: any[];
    setting: string;
    style: string;
  }): Promise<{ generated_image_b64: string; image_status: string }> {
    this.logger.log(`LangGraph: POST /generate-drawing-image style=${input.style}`);
    const res = await fetch(`${this.baseUrl}/generate-drawing-image`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(input),
      signal: AbortSignal.timeout(10 * 60_000),
    });
    if (!res.ok) throw new Error(`LangGraph drawing image failed: ${res.status} ${await res.text()}`);
    return res.json();
  }

  async generateBeatImage(input: {
    characters: any[];
    setting: string;
    narrative_text: string;
    beat_type: string;
    emotional_tone: string;
  }): Promise<{ scene_image_b64: string; image_prompt: string; image_status: string }> {
    this.logger.log(`LangGraph: POST /generate-beat-image type=${input.beat_type}`);
    const res = await fetch(`${this.baseUrl}/generate-beat-image`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(input),
      signal: AbortSignal.timeout(10 * 60_000), // 10 min — image can be slow
    });
    if (!res.ok) throw new Error(`LangGraph image failed: ${res.status} ${await res.text()}`);
    return res.json();
  }
}
