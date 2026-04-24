import { ParentDailyConfig } from '../../config/entities/parent-daily-config.entity';
import { Scene } from '../../scene/entities/scene.entity';
export declare class ChildReflection {
    id: string;
    child_id: string;
    config_id: string;
    config: ParentDailyConfig;
    scene_id: string;
    scene: Scene;
    reflection_text: string;
    created_at: Date;
}
