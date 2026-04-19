import { Entity, PrimaryGeneratedColumn, Column, CreateDateColumn } from 'typeorm';

@Entity('species_safety_overrides')
export class SpeciesSafetyOverride {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ unique: true })
  species_name: string;

  @Column()
  display_name: string;

  @Column('text')
  child_safe_definition: string;

  @Column('text', { array: true })
  appearance_traits: string[];

  @Column('text', { array: true })
  behavior_traits: string[];

  @Column('text', { array: true })
  forbidden_concepts: string[];

  @Column('text')
  recommended_lesson: string;

  @CreateDateColumn()
  created_at: Date;
}
