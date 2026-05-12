import {
  Entity,
  PrimaryGeneratedColumn,
  Column,
  UpdateDateColumn,
  OneToOne,
  JoinColumn,
} from 'typeorm';
import { StorySession } from '../../session/entities/story-session.entity';

export interface CharacterInfo {
  name: string;
  species: string;
  role: 'protagonist' | 'supporting';
  traits: string[];
  visual?: string; // locked physical description used in every image prompt for consistency
}

@Entity('world_states')
export class WorldState {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid')
  session_id: string;

  @Column()
  theme: string;

  @Column('jsonb', { default: [] })
  characters: CharacterInfo[];

  @Column({ default: '' })
  setting: string;

  @Column('text', { default: '' })
  plot_so_far: string;

  @Column('text', { array: true, default: [] })
  child_choices: string[];

  @Column('text', { array: true, default: [] })
  moral_lessons: string[];

  @OneToOne(() => StorySession, session => session.world_state)
  @JoinColumn({ name: 'session_id' })
  session: StorySession;

  @UpdateDateColumn()
  updated_at: Date;
}
