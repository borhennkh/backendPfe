import {
  Entity,
  PrimaryGeneratedColumn,
  Column,
  CreateDateColumn,
  ManyToOne,
  JoinColumn,
  OneToOne,
} from 'typeorm';
import { ParentDailyConfig } from '../../config/entities/parent-daily-config.entity';
import { WorldState } from '../../world-state/entities/world-state.entity';

export interface BeatData {
  beat_number: number;
  beat_type: 'encounter' | 'obstacle' | 'choice' | 'consequence' | 'resolution';
  narrative_text: string;
  choice_prompt: string;
  choice_options: string[];
  scene_image_b64: string;
  image_status: 'pending' | 'generating' | 'ready' | 'failed';
  image_prompt: string;
  choice_made: string | null;
  choice_index_made: number | null;
  choice_timestamp: string | null;
  // Carried forward so the next generation level has the right accumulated context
  plot_so_far_after: string;
  child_choices_after: string[];
  moral_lessons_after: string[];
}

// Minimal blueprint stored in the session so background jobs can access beat plans
// without re-running StoryArchitect.
export interface StoredBlueprint {
  title: string;
  beat_plans: Array<{
    beat_number: number;
    beat_type: 'encounter' | 'obstacle' | 'choice' | 'consequence' | 'resolution';
    summary: string;
    emotional_tone: string;
  }>;
  characters: Array<{
    name: string;
    species: string;
    role: 'protagonist' | 'supporting';
    traits: string[];
    visual?: string;
  }>;
  setting: string;
}

// beats_tree key format:
//   "root"      — beat 1 (no prior choices)
//   "2-0"       — beat 2, child chose option 0 on beat 1
//   "2-1"       — beat 2, child chose option 1 on beat 1
//   "3-01"      — beat 3, child chose 0 on beat 1 then 1 on beat 2
//   "4-010"     — beat 4, choices 0→1→0
//   "5-0101"    — beat 5, choices 0→1→0→1

@Entity('story_sessions')
export class StorySession {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid')
  config_id: string;

  @Column('uuid')
  child_id: string;

  @Column()
  age_group: string;

  @Column({ default: '' })
  value_focus: string;

  @Column({ default: 'generating' })
  status: string; // generating | ready | in_progress | completed | error

  @Column({ default: 1 })
  current_beat: number;

  // Branch tree of all pre-generated beat variants keyed by choice path
  @Column('jsonb', { default: {} })
  beats_tree: Record<string, BeatData>;

  // Sequence of choice indices the child has made, e.g. "01" = chose 0 on beat 1, 1 on beat 2
  @Column({ default: '' })
  choice_path: string;

  // Blueprint stored so background jobs can access beat plans after session creation
  @Column('jsonb', { nullable: true })
  blueprint: StoredBlueprint | null;

  @ManyToOne(() => ParentDailyConfig, config => config.story_sessions)
  @JoinColumn({ name: 'config_id' })
  config: ParentDailyConfig;

  @OneToOne(() => WorldState, worldState => worldState.session, { cascade: true })
  world_state: WorldState;

  @CreateDateColumn()
  created_at: Date;

  @Column('timestamp', { nullable: true })
  completed_at: Date;
}
