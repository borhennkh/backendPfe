import { Entity, PrimaryGeneratedColumn, Column } from 'typeorm';

@Entity('story_characters')
export class StoryCharacter {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ unique: true })
  name: string;

  @Column()
  character_type: string; // 'magical' | 'animal' | 'fantastical' | 'elemental' | 'whimsical'

  @Column('text', { array: true, default: '{}' })
  compatible_worlds: string[];

  @Column()
  icon_emoji: string;

  @Column({ type: 'text' })
  safe_description: string;

  @Column({ default: true })
  is_active: boolean;
}
