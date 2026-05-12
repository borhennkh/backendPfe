import { Repository } from 'typeorm';
import { ParentDailyConfig } from '../config/entities/parent-daily-config.entity';
import { GeneratedStory } from './entities/generated-story.entity';
import { AiService } from '../ai/ai.service';
import { SafetyService } from '../safety/safety.service';
export declare class StoryService {
    private storyRepo;
    private aiService;
    private safetyService;
    private readonly logger;
    constructor(storyRepo: Repository<GeneratedStory>, aiService: AiService, safetyService: SafetyService);
    triggerGeneration(config: ParentDailyConfig, sceneSet: any): Promise<GeneratedStory>;
    orchestrateGeneration(config: ParentDailyConfig, sceneSet: any, safetyOverrides: any): Promise<GeneratedStory>;
    getStoriesForChild(childId: string): Promise<GeneratedStory[]>;
    getStoryDetail(storyId: string): Promise<GeneratedStory | null>;
}
