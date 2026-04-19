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
    const config = this.configRepo.create({
      ...data,
      status: 'pending',
      config_date: new Date(),
    });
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
