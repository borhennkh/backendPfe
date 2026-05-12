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
var SafetyGuardianService_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.SafetyGuardianService = void 0;
const common_1 = require("@nestjs/common");
const ai_service_1 = require("../ai/ai.service");
let SafetyGuardianService = SafetyGuardianService_1 = class SafetyGuardianService {
    aiService;
    logger = new common_1.Logger(SafetyGuardianService_1.name);
    constructor(aiService) {
        this.aiService = aiService;
    }
    async review(input) {
        this.logger.log('Running safety review...');
        const system = `You are a child safety reviewer for a kids' story app.
Review content for children aged ${input.age_group} years.
Flag and fix: violence, fear, scary imagery, adult themes, inappropriate language, or anything unsuitable for children.
If content is safe, return it unchanged. Always respond with valid JSON.`;
        const user = `Review this content for safety:

Narrative text: "${input.narrative_text}"
Choice prompt: "${input.choice_prompt}"
Image prompt: "${input.image_prompt}"

Return JSON:
{
  "safe": true/false,
  "issues": ["list of issues found, empty array if none"],
  "fixed_narrative": "safe version of narrative (unchanged if already safe)",
  "fixed_choice_prompt": "safe version of choice prompt (unchanged if already safe)",
  "fixed_image_prompt": "safe version of image prompt (unchanged if already safe)"
}`;
        return this.aiService.chat(system, user, true);
    }
};
exports.SafetyGuardianService = SafetyGuardianService;
exports.SafetyGuardianService = SafetyGuardianService = SafetyGuardianService_1 = __decorate([
    (0, common_1.Injectable)(),
    __metadata("design:paramtypes", [ai_service_1.AiService])
], SafetyGuardianService);
//# sourceMappingURL=safety-guardian.service.js.map