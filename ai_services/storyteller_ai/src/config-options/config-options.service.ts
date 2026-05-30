import { Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { StoryWorld } from './entities/story-world.entity';
import { NarrativeTone } from './entities/narrative-tone.entity';
import { StoryValue } from './entities/story-value.entity';
import { StoryCharacter } from './entities/story-character.entity';

const STORY_MOODS = [
  'Lighthearted & Funny',
  'Warm & Cozy',
  'Epic & Grand',
  'Mysterious & Suspenseful',
  'Adventurous & Exciting',
  'Calm & Gentle',
];

@Injectable()
export class ConfigOptionsService {
  constructor(
    @InjectRepository(StoryWorld) private worldRepo: Repository<StoryWorld>,
    @InjectRepository(NarrativeTone) private toneRepo: Repository<NarrativeTone>,
    @InjectRepository(StoryValue) private valueRepo: Repository<StoryValue>,
    @InjectRepository(StoryCharacter) private characterRepo: Repository<StoryCharacter>,
  ) {}

  async getAll() {
    const [worlds, tones, values, characters] = await Promise.all([
      this.worldRepo.find({ where: { is_active: true }, order: { name: 'ASC' } }),
      this.toneRepo.find({ where: { is_active: true }, order: { name: 'ASC' } }),
      this.valueRepo.find({ where: { is_active: true }, order: { category: 'ASC', name: 'ASC' } }),
      this.characterRepo.find({ where: { is_active: true }, order: { character_type: 'ASC', name: 'ASC' } }),
    ]);

    return {
      worlds: worlds.map(w => ({
        id: w.id,
        name: w.name,
        description: w.description,
        icon_emoji: w.icon_emoji,
        compatible_character_hints: w.compatible_character_hints,
        season: w.season,
      })),
      tones: tones.map(t => ({
        id: t.id,
        name: t.name,
        description: t.description,
        icon_emoji: t.icon_emoji,
      })),
      values: values.map(v => ({
        id: v.id,
        name: v.name,
        category: v.category,
      })),
      characters: characters.map(c => ({
        id: c.id,
        name: c.name,
        character_type: c.character_type,
        compatible_worlds: c.compatible_worlds,
        icon_emoji: c.icon_emoji,
      })),
      moods: STORY_MOODS,
    };
  }
}
