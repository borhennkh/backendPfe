import { Injectable, NotFoundException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { ParentDailyConfig } from './entities/parent-daily-config.entity';

@Injectable()
export class ConfigService {
  constructor(
    @InjectRepository(ParentDailyConfig)
    private configRepo: Repository<ParentDailyConfig>,
  ) {}

  async createConfig(data: Partial<ParentDailyConfig>): Promise<ParentDailyConfig> {
    // Keep legacy fields in sync so sport/scene services keep working without change
    const resolved: Partial<ParentDailyConfig> = {
      ...data,
      status: 'pending',
      config_date: new Date(),
    };
    if (data.narrative_tone && !data.active_theme) {
      resolved.active_theme = data.narrative_tone;
    }
    if (data.selected_characters?.length && !data.selected_species?.length) {
      resolved.selected_species = data.selected_characters;
    }
    const config = this.configRepo.create(resolved);
    return await this.configRepo.save(config);
  }

  async getLatestConfigForChild(childId: string): Promise<ParentDailyConfig> {
    const config = await this.configRepo.findOne({
      where: { child_id: childId },
      order: { created_at: 'DESC' },
    });
    
    if (!config) {
      throw new NotFoundException(`No active configuration found for child ${childId}`);
    }
    return config;
  }
}
