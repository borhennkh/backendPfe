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
var AiService_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.AiService = void 0;
const common_1 = require("@nestjs/common");
const config_1 = require("@nestjs/config");
let AiService = AiService_1 = class AiService {
    configService;
    logger = new common_1.Logger(AiService_1.name);
    apiKey;
    constructor(configService) {
        this.configService = configService;
        this.apiKey = this.configService.get('MISTRAL_API_KEY') || 'xm3tRcIpA4X5otomR3cVHZ0jlfRLOTV3';
        if (!this.apiKey) {
            this.logger.error('MISTRAL_API_KEY is not defined in environment variables');
        }
    }
    async generateStory(systemPrompt, userPrompt) {
        try {
            this.logger.log('Sending request to Mistral AI API...');
            const response = await fetch('https://api.mistral.ai/v1/chat/completions', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${this.apiKey}`
                },
                body: JSON.stringify({
                    model: "mistral-large-latest",
                    response_format: { type: "json_object" },
                    messages: [
                        { role: "system", content: systemPrompt },
                        { role: "user", content: userPrompt }
                    ]
                })
            });
            if (!response.ok) {
                const errorText = await response.text();
                this.logger.error(`Mistral API Error (${response.status}): ${errorText}`);
                throw new Error(`Mistral API failed with status ${response.status}`);
            }
            const data = await response.json();
            const responseText = data.choices[0].message.content;
            return JSON.parse(responseText);
        }
        catch (error) {
            this.logger.error(`Failed to generate story from Mistral AI: ${error.message}`, error.stack);
            throw new common_1.HttpException('AI generation failed. Please try again later.', common_1.HttpStatus.INTERNAL_SERVER_ERROR);
        }
    }
};
exports.AiService = AiService;
exports.AiService = AiService = AiService_1 = __decorate([
    (0, common_1.Injectable)(),
    __metadata("design:paramtypes", [config_1.ConfigService])
], AiService);
//# sourceMappingURL=ai.service.js.map