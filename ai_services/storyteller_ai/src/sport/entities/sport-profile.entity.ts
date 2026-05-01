import { Entity, PrimaryGeneratedColumn, Column, CreateDateColumn, UpdateDateColumn } from 'typeorm';

@Entity('sport_profiles')
export class SportProfile {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid', { unique: true })
  child_id: string;

  @Column('int', { default: 1 })
  fitness_level: number; // 1–10

  @Column('int', { default: 0 })
  total_completions: number;

  @Column('int', { default: 0 })
  completions_at_current_level: number; // resets on level-up

  @Column('int', { default: 0 })
  current_streak: number;

  @Column('int', { default: 0 })
  best_streak: number;

  @Column('date', { nullable: true })
  last_activity_date: string | null;

  @CreateDateColumn()
  created_at: Date;

  @UpdateDateColumn()
  updated_at: Date;
}
