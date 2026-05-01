import { Entity, PrimaryGeneratedColumn, Column, CreateDateColumn } from 'typeorm';

@Entity('sport_sessions')
export class SportSession {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid')
  child_id: string;

  @Column()
  exercise_id: string;

  @Column()
  display_name: string; // may be story-themed

  @Column('int')
  target_reps: number;

  @Column('int')
  actual_reps: number;

  @Column('uuid', { nullable: true })
  story_session_id: string | null;

  @Column('int')
  level_before: number;

  @Column('int')
  level_after: number;

  @CreateDateColumn()
  completed_at: Date;
}
