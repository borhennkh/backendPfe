import { SceneSet } from './scene-set.entity';
import { ChildReflection } from '../../reflection/entities/child-reflection.entity';
export declare class Scene {
    id: string;
    scene_set_id: string;
    scene_set: SceneSet;
    scene_order: number;
    image_filename: string;
    setting_type: string;
    narrative_anchor: string;
    created_at: Date;
    reflections: ChildReflection[];
}
