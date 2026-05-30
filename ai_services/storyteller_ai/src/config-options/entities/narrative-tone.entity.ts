import { Entity, PrimaryGeneratedColumn, Column } from 'typeorm';

@Entity('narrative_tones')
export class NarrativeTone {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ unique: true })
  name: string;

  @Column()
  description: string;

  @Column()
  icon_emoji: string;

  @Column({ default: true })
  is_active: boolean;
}
