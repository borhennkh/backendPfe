import { Entity, PrimaryGeneratedColumn, Column, CreateDateColumn, ManyToOne, JoinColumn } from 'typeorm';
import { ParentDailyConfig } from '../../config/entities/parent-daily-config.entity';
import { SceneSet } from '../../scene/entities/scene-set.entity';

@Entity('generated_stories')
export class GeneratedStory {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid')
  child_id: string;

  @Column('uuid')
  config_id: string;

  @ManyToOne(() => ParentDailyConfig, config => config.generated_stories)
  @JoinColumn({ name: 'config_id' })
  config: ParentDailyConfig;

  @Column('uuid')
  scene_set_id: string;

  @ManyToOne(() => SceneSet, set => set.generated_stories)
  @JoinColumn({ name: 'scene_set_id' })
  scene_set: SceneSet;

  @Column()
  story_title: string;

  @Column('jsonb')
  story_content: any;

  @CreateDateColumn()
  created_at: Date;

  @Column('timestamp', { nullable: true })
  last_accessed: Date;
}
