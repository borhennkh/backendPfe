import { Entity, PrimaryGeneratedColumn, Column } from 'typeorm';

@Entity('story_values')
export class StoryValue {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ unique: true })
  name: string;

  @Column()
  category: string; // 'social' | 'character' | 'relationship' | 'growth'

  @Column({ default: true })
  is_active: boolean;
}
