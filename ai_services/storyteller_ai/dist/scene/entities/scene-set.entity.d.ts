import { Scene } from './scene.entity';
import { ParentDailyConfig } from '../../config/entities/parent-daily-config.entity';
import { GeneratedStory } from '../../story/entities/generated-story.entity';
export declare class SceneSet {
    id: string;
    set_name: string;
    theme: string;
    value_tags: string[];
    scene_count: number;
    species_compatibility: {
        allowed: string[];
        disallowed: string[];
    };
    character_count_range: {
        min: number;
        max: number;
    };
    folder_path: string;
    created_at: Date;
    is_active: boolean;
    scenes: Scene[];
    parent_daily_configs: ParentDailyConfig[];
    generated_stories: GeneratedStory[];
}
