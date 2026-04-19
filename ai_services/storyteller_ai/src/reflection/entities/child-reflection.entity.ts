import { Entity, PrimaryGeneratedColumn, Column, CreateDateColumn, ManyToOne, JoinColumn } from 'typeorm';
import { ParentDailyConfig } from '../../config/entities/parent-daily-config.entity';
import { Scene } from '../../scene/entities/scene.entity';

@Entity('child_reflections')
export class ChildReflection {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid')
  child_id: string;

  @Column('uuid')
  config_id: string;

  @ManyToOne(() => ParentDailyConfig, config => config.reflections)
  @JoinColumn({ name: 'config_id' })
  config: ParentDailyConfig;

  @Column('uuid')
  scene_id: string;

  @ManyToOne(() => Scene, scene => scene.reflections)
  @JoinColumn({ name: 'scene_id' })
  scene: Scene;

  @Column('text')
  reflection_text: string;

  @CreateDateColumn()
  created_at: Date;
}
