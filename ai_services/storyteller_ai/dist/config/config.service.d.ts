import { Repository } from 'typeorm';
import { ParentDailyConfig } from './entities/parent-daily-config.entity';
export declare class ConfigService {
    private configRepo;
    constructor(configRepo: Repository<ParentDailyConfig>);
    createConfig(data: Partial<ParentDailyConfig>): Promise<ParentDailyConfig>;
    getLatestConfigForChild(childId: string): Promise<ParentDailyConfig>;
}
