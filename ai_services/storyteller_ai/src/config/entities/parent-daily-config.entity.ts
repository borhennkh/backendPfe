import { Entity, PrimaryGeneratedColumn, Column, CreateDateColumn, ManyToOne, JoinColumn, OneToMany } from 'typeorm';
import { SceneSet } from '../../scene/entities/scene-set.entity';
import { ChildReflection } from '../../reflection/entities/child-reflection.entity';
import { GeneratedStory } from '../../story/entities/generated-story.entity';
import { StorySession } from '../../session/entities/story-session.entity';

@Entity('parent_daily_configs')
export class ParentDailyConfig {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid')
  parent_id: string;

  @Column('uuid')
  child_id: string;

  @Column('date')
  config_date: Date;

  @Column()
  active_theme: string;

  @Column('text', { array: true })
  selected_species: string[];

  @Column('int')
  character_count: number;

  @Column()
  value_focus: string;

  // ── New variety fields (added in variety expansion) ──────────────────────
  @Column({ nullable: true })
  story_world: string;

  @Column({ nullable: true })
  narrative_tone: string;

  @Column({ nullable: true })
  story_mood: string;

  @Column('text', { array: true, nullable: true })
  selected_characters: string[];

  @Column({ default: '4-6' })
  age_group: string; // "4-6" | "7-9" | "10-12"

  @Column({ default: 'pending' })
  status: string; // "pending", "in_progress", "completed"

  @Column('uuid', { nullable: true })
  selected_scene_set_id: string;

  @ManyToOne(() => SceneSet, set => set.parent_daily_configs)
  @JoinColumn({ name: 'selected_scene_set_id' })
  selected_scene_set: SceneSet;

  @CreateDateColumn()
  created_at: Date;

  @OneToMany(() => ChildReflection, ref => ref.config)
  reflections: ChildReflection[];

  @OneToMany(() => GeneratedStory, story => story.config)
  generated_stories: GeneratedStory[];

  @OneToMany(() => StorySession, session => session.config)
  story_sessions: StorySession[];
}
