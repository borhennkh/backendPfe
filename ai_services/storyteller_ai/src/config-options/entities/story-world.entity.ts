import { Entity, PrimaryGeneratedColumn, Column } from 'typeorm';

@Entity('story_worlds')
export class StoryWorld {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ unique: true })
  name: string;

  @Column()
  description: string;

  @Column()
  icon_emoji: string;

  @Column('text', { array: true, default: '{}' })
  compatible_character_hints: string[];

  @Column({ default: true })
  is_active: boolean;

  @Column({ nullable: true })
  season: string;
}
