import { Entity, PrimaryGeneratedColumn, Column, CreateDateColumn } from 'typeorm';

@Entity('places_safety_overrides')
export class PlaceSafetyOverride {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ unique: true })
  place_name: string;

  @Column()
  display_name: string;

  @Column('text')
  child_safe_definition: string;

  @Column('text', { array: true })
  forbidden_concepts: string[];

  @CreateDateColumn()
  created_at: Date;
}
