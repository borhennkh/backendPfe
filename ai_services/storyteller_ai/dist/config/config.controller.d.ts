import { ConfigService } from './config.service';
export declare class ConfigController {
    private readonly configService;
    constructor(configService: ConfigService);
    createConfig(configData: any): Promise<import("./entities/parent-daily-config.entity").ParentDailyConfig>;
    getLatestConfig(childId: string): Promise<import("./entities/parent-daily-config.entity").ParentDailyConfig>;
}
