"use strict";
var __decorate = (this && this.__decorate) || function (decorators, target, key, desc) {
    var c = arguments.length, r = c < 3 ? target : desc === null ? desc = Object.getOwnPropertyDescriptor(target, key) : desc, d;
    if (typeof Reflect === "object" && typeof Reflect.decorate === "function") r = Reflect.decorate(decorators, target, key, desc);
    else for (var i = decorators.length - 1; i >= 0; i--) if (d = decorators[i]) r = (c < 3 ? d(r) : c > 3 ? d(target, key, r) : d(target, key)) || r;
    return c > 3 && r && Object.defineProperty(target, key, r), r;
};
var __metadata = (this && this.__metadata) || function (k, v) {
    if (typeof Reflect === "object" && typeof Reflect.metadata === "function") return Reflect.metadata(k, v);
};
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
var AiService_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.AiService = void 0;
const common_1 = require("@nestjs/common");
const config_1 = require("@nestjs/config");
const groq_sdk_1 = __importDefault(require("groq-sdk"));
let AiService = AiService_1 = class AiService {
    configService;
    logger = new common_1.Logger(AiService_1.name);
    groq;
    modalEndpoint;
    constructor(configService) {
        this.configService = configService;
        this.groq = new groq_sdk_1.default({
            apiKey: this.configService.get('GROQ_API_KEY'),
        });
        this.modalEndpoint = this.configService.get('HF_API_URL') ?? '';
    }
    async chat(systemPrompt, userPrompt, jsonMode = false) {
        try {
            this.logger.log('Sending request to Groq...');
            const response = await this.groq.chat.completions.create({
                model: 'llama-3.1-8b-instant',
                messages: [
                    { role: 'system', content: systemPrompt },
                    { role: 'user', content: userPrompt },
                ],
                ...(jsonMode && { response_format: { type: 'json_object' } }),
            });
            const content = response.choices[0].message.content;
            return jsonMode ? JSON.parse(content ?? '{}') : content;
        }
        catch (error) {
            this.logger.error(`Groq request failed: ${error.message}`);
            throw new common_1.HttpException('AI request failed.', common_1.HttpStatus.INTERNAL_SERVER_ERROR);
        }
    }
    async generateImage(prompt, negativePrompt, controlImageBase64) {
        try {
            this.logger.log('Sending image generation request to Modal...');
            const controller = new AbortController();
            const timeout = setTimeout(() => controller.abort(), 10 * 60 * 1000);
            let response;
            try {
                response = await fetch(this.modalEndpoint, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        prompt,
                        negative_prompt: negativePrompt,
                        control_image: controlImageBase64,
                    }),
                    signal: controller.signal,
                });
            }
            finally {
                clearTimeout(timeout);
            }
            if (!response.ok) {
                const err = await response.text();
                throw new Error(`Modal returned ${response.status}: ${err}`);
            }
            const data = await response.json();
            return data.image;
        }
        catch (error) {
            this.logger.error(`Image generation failed: ${error.message}`);
            throw new common_1.HttpException('Image generation failed.', common_1.HttpStatus.INTERNAL_SERVER_ERROR);
        }
    }
};
exports.AiService = AiService;
exports.AiService = AiService = AiService_1 = __decorate([
    (0, common_1.Injectable)(),
    __metadata("design:paramtypes", [config_1.ConfigService])
], AiService);
//# sourceMappingURL=ai.service.js.map