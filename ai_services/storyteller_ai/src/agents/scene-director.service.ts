import { Injectable, Logger } from '@nestjs/common';
import { AiService } from '../ai/ai.service';
import { CharacterBlueprint } from './story-architect.service';
import { CharacterInfo } from '../world-state/entities/world-state.entity';
import * as fs from 'fs';
import * as path from 'path';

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

const NEGATIVE_PROMPT =
  'realistic, photorealistic, dark, scary, violence, blood, adult, horror, uncanny, ' +
  'text, words, ugly, bad anatomy, deformed, watercolor, vintage, retro, old fashioned, ' +
  'faded colors, grainy, low quality, blurry, sketch, pencil, monochrome, washed out';

@Injectable()
export class SceneDirectorService {
  private readonly logger = new Logger(SceneDirectorService.name);

  constructor(private aiService: AiService) {}

  async generateScene(input: SceneDirectorInput): Promise<SceneDirectorOutput> {
    this.logger.log(`Generating scene for beat type: ${input.beat_type}`);

    const imagePrompt = await this.buildImagePrompt(input);
    const controlImageB64 = this.loadScribbleTemplate(input.beat_type);

    const scene_image_b64 = await this.aiService.generateImage(
      imagePrompt,
      NEGATIVE_PROMPT,
      controlImageB64,
    );

    return { scene_image_b64, image_prompt: imagePrompt };
  }

  private async buildImagePrompt(input: SceneDirectorInput): Promise<string> {
    const characterSummary = input.characters
      .map(c => {
        const traits = 'traits' in c && (c as any).traits?.length
          ? `, ${(c as any).traits.slice(0, 2).join(', ')}`
          : '';
        return `a cute ${c.species} named ${c.name}${traits}`;
      })
      .join(' and ');

    const system = `You are an art director for a modern children's digital picture book. Write a single image generation prompt under 70 words.
Describe characters, their expressions, the setting, lighting, and mood vividly.
Do NOT use the words watercolor, vintage, or sketch. Focus on vibrant, modern, high-quality digital art.`;

    const user = `Characters: ${characterSummary}
Setting: ${input.setting}
What is happening: ${input.narrative_text.slice(0, 350)}
Mood: ${input.emotional_tone}

Write a prompt starting with: "masterpiece, best quality, highly detailed, children's book digital illustration, vibrant colors, soft warm lighting, cute expressive characters, magical atmosphere, sharp focus, professional art,"
Then describe the specific scene.`;

    return this.aiService.chat(system, user, false) as Promise<string>;
  }

  private loadScribbleTemplate(beatType: string): string {
    const templatePath = path.join(
      process.cwd(),
      'assets',
      'scene_templates',
      `${beatType}.png`,
    );

    if (!fs.existsSync(templatePath)) {
      this.logger.warn(`Template not found: ${templatePath}, using fallback encounter.png`);
      const fallback = path.join(process.cwd(), 'assets', 'scene_templates', 'encounter.png');
      return fs.readFileSync(fallback).toString('base64');
    }

    return fs.readFileSync(templatePath).toString('base64');
  }
}
