import { Injectable, NotFoundException, BadRequestException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { SceneSet } from './entities/scene-set.entity';
import { ParentDailyConfig } from '../config/entities/parent-daily-config.entity';

@Injectable()
export class SceneService {
  constructor(
    @InjectRepository(SceneSet) private sceneSetRepo: Repository<SceneSet>,
    @InjectRepository(ParentDailyConfig) private configRepo: Repository<ParentDailyConfig>
  ) {}

  async selectDailySceneSet(configId: string): Promise<SceneSet> {
    const config = await this.configRepo.findOne({ where: { id: configId } });
    if (!config) throw new NotFoundException('Config not found');
    if (config.status !== 'pending') throw new BadRequestException('Config is already in progress or completed');

    // Find all active scene sets that match the theme
    const matchingSets = await this.sceneSetRepo.find({
      where: { theme: config.active_theme, is_active: true },
      relations: ['scenes']
    });

    if (!matchingSets.length) throw new NotFoundException('No matching Scene Set found for the selected theme');

    // In a real app, you would add more complex filtering based on character count and species compatibility
    // For now we pick the first one
    const selectedSet = matchingSets[0];

    // Update config
    config.selected_scene_set_id = selectedSet.id;
    config.status = 'in_progress';
    await this.configRepo.save(config);

    return selectedSet;
  }

  async getActiveSceneSetForConfig(configId: string): Promise<SceneSet> {
    const config = await this.configRepo.findOne({ where: { id: configId }, relations: ['selected_scene_set', 'selected_scene_set.scenes'] });
    if (!config || !config.selected_scene_set) {
      throw new NotFoundException('No active scene set for this config');
    }
    
    // sorting scenes
    config.selected_scene_set.scenes.sort((a, b) => a.scene_order - b.scene_order);
    return config.selected_scene_set;
  }
}
