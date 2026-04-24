import { ParentDailyConfig } from '../../config/entities/parent-daily-config.entity';
import { SceneSet } from '../../scene/entities/scene-set.entity';
export declare class GeneratedStory {
    id: string;
    child_id: string;
    config_id: string;
    config: ParentDailyConfig;
    scene_set_id: string;
    scene_set: SceneSet;
    story_title: string;
    story_content: any;
    created_at: Date;
    last_accessed: Date;
}
