import { Entity, PrimaryGeneratedColumn, Column, CreateDateColumn, ManyToOne, JoinColumn, OneToMany } from 'typeorm';
import { SceneSet } from './scene-set.entity';
import { ChildReflection } from '../../reflection/entities/child-reflection.entity';

@Entity('scenes')
export class Scene {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid')
  scene_set_id: string;

  @ManyToOne(() => SceneSet, set => set.scenes)
  @JoinColumn({ name: 'scene_set_id' })
  scene_set: SceneSet;

  @Column('int')
  scene_order: number;

  @Column()
  image_filename: string;

  @Column()
  setting_type: string;

  @Column('text')
  narrative_anchor: string;

  @CreateDateColumn()
  created_at: Date;

  @OneToMany(() => ChildReflection, ref => ref.scene)
  reflections: ChildReflection[];
}
