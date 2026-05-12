import { SceneSet } from '../../scene/entities/scene-set.entity';
import { ChildReflection } from '../../reflection/entities/child-reflection.entity';
import { GeneratedStory } from '../../story/entities/generated-story.entity';
import { StorySession } from '../../session/entities/story-session.entity';
export declare class ParentDailyConfig {
    id: string;
    parent_id: string;
    child_id: string;
    config_date: Date;
    active_theme: string;
    selected_species: string[];
    character_count: number;
    value_focus: string;
    age_group: string;
    status: string;
    selected_scene_set_id: string;
    selected_scene_set: SceneSet;
    created_at: Date;
    reflections: ChildReflection[];
    generated_stories: GeneratedStory[];
    story_sessions: StorySession[];
}
