import { ConfigService } from '@nestjs/config';
export declare class AiService {
    private configService;
    private readonly logger;
    private apiKey;
    constructor(configService: ConfigService);
    generateStory(systemPrompt: string, userPrompt: string): Promise<any>;
}
