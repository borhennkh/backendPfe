import { Entity, PrimaryGeneratedColumn, Column, CreateDateColumn, OneToMany } from 'typeorm';
import { Scene } from './scene.entity';
import { ParentDailyConfig } from '../../config/entities/parent-daily-config.entity';
import { GeneratedStory } from '../../story/entities/generated-story.entity';

@Entity('scene_sets')
export class SceneSet {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column()
  set_name: string;

  @Column()
  theme: string;

  @Column('text', { array: true })
  value_tags: string[];

  @Column('int')
  scene_count: number;

  @Column('jsonb')
  species_compatibility: { allowed: string[]; disallowed: string[] };

  @Column('jsonb')
  character_count_range: { min: number; max: number };

  @Column()
  folder_path: string;

  @CreateDateColumn()
  created_at: Date;

  @Column({ default: true })
  is_active: boolean;

  @OneToMany(() => Scene, scene => scene.scene_set)
  scenes: Scene[];

  @OneToMany(() => ParentDailyConfig, config => config.selected_scene_set)
  parent_daily_configs: ParentDailyConfig[];

  @OneToMany(() => GeneratedStory, story => story.scene_set)
  generated_stories: GeneratedStory[];
}
