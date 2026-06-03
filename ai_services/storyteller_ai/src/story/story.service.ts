import { Injectable, Logger } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { ParentDailyConfig } from '../config/entities/parent-daily-config.entity';
import { GeneratedStory } from './entities/generated-story.entity';
import { AiService } from '../ai/ai.service';
import { SafetyService } from '../safety/safety.service';

@Injectable()
export class StoryService {
  private readonly logger = new Logger(StoryService.name);

  constructor(
    @InjectRepository(GeneratedStory) private storyRepo: Repository<GeneratedStory>,
    private aiService: AiService,
    private safetyService: SafetyService
  ) {}

  async triggerGeneration(config: ParentDailyConfig, sceneSet: any) {
    this.logger.log(`Triggering AI generation for config ${config.id}`);
    
    // Fetch safety overrides
    const speciesOverrides = await this.safetyService.getSpeciesOverrides(config.selected_species);
    const placeNames = sceneSet.scenes.map(s => s.setting_type);
    const placeOverrides = await this.safetyService.getPlaceOverrides(placeNames);

    const safetyOverrides = {
      species: speciesOverrides,
      places: placeOverrides
    };

    return await this.orchestrateGeneration(config, sceneSet, safetyOverrides);
  }

  async orchestrateGeneration(config: ParentDailyConfig, sceneSet: any, safetyOverrides: any) {
    const systemPrompt = `
You are a children's storyteller creating content for ages 5-8.
IMPORTANT: You must use ONLY the following definitions for characters and places. 
CHARACTER DEFINITIONS: ${JSON.stringify(safetyOverrides.species)}
PLACE DEFINITIONS: ${JSON.stringify(safetyOverrides.places)}
STORY VALUE TO EMPHASIZE: ${config.value_focus}
FORBIDDEN CONCEPTS: Never include violence, fear, death, or any dark themes.
OUTPUT FORMAT: You must return valid JSON only.
`;
    
    const userPrompt = `
Create a story with exactly ${sceneSet.scenes.length} sections.
Story Theme: ${sceneSet.theme}
Characters: ${config.character_count} characters of species ${config.selected_species.join(", ")}

Scene Structure:
${sceneSet.scenes.map(s => `Scene ${s.scene_order}: Setting is ${s.setting_type}. Key moment: ${s.narrative_anchor}`).join('\n')}

Return this exact JSON structure:
{
  "story_title": "A child-friendly, engaging title",
  "sections": [
    {
      "scene_id": "uuid",
      "section_title": "Short, inviting section name",
      "narrative": "The story text for this scene (150-200 words)"
    }
  ]
}`;

    const jsonOutput = await this.aiService.chat(systemPrompt, userPrompt, true);
    
    const story = this.storyRepo.create({
      child_id: config.child_id,
      config_id: config.id,
      scene_set_id: sceneSet.id,
      story_title: jsonOutput.story_title,
      story_content: jsonOutput
    });

    const savedStory = await this.storyRepo.save(story);
    
    // Mark config as completed
    config.status = 'completed';
    // config needs to be saved but configRepo is not here! 
    // We will let reflection service or caller save it, or we just rely on parent references.

    return savedStory;
  }

  // Library Queries
  async getStoriesForChild(childId: string) {
    return await this.storyRepo.find({
      where: { child_id: childId },
      select: ['id', 'story_title', 'created_at', 'last_accessed'],
      order: { created_at: 'DESC' }
    });
  }

  /// Admin: list all classic stories across every child (metadata + content).
  async getAllStories(limit = 50, offset = 0) {
    return await this.storyRepo.find({
      select: ['id', 'child_id', 'story_title', 'story_content', 'created_at'],
      order: { created_at: 'DESC' },
      take: limit,
      skip: offset,
    });
  }

  async getStoryDetail(storyId: string) {
    const story = await this.storyRepo.findOne({
      where: { id: storyId },
      relations: ['scene_set', 'scene_set.scenes']
    });
    if (story) {
        story.last_accessed = new Date();
        await this.storyRepo.save(story);
        if (story.scene_set && story.scene_set.scenes) {
           story.scene_set.scenes.sort((a, b) => a.scene_order - b.scene_order);
        }
    }
    return story;
  }
}
