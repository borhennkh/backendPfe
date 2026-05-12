import { ConfigService } from '@nestjs/config';
export declare class AiService {
    private configService;
    private readonly logger;
    private groq;
    private modalEndpoint;
    constructor(configService: ConfigService);
    chat(systemPrompt: string, userPrompt: string, jsonMode?: boolean): Promise<any>;
    generateImage(prompt: string, negativePrompt: string, controlImageBase64: string): Promise<string>;
}
