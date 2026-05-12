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
var ChildAdapterService_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.ChildAdapterService = void 0;
const common_1 = require("@nestjs/common");
const ai_service_1 = require("../ai/ai.service");
const AGE_GUIDELINES = {
    '4-6': 'Use very simple words (max 2 syllables preferred). Very short sentences (5-8 words). Concrete, vivid imagery. No abstract concepts.',
    '7-9': 'Use clear language. Sentences up to 12 words. Simple cause-and-effect. Can introduce mild moral dilemmas.',
    '10-12': 'Normal vocabulary. Compound sentences okay. Can explore nuanced emotions and moral complexity.',
};
let ChildAdapterService = ChildAdapterService_1 = class ChildAdapterService {
    aiService;
    logger = new common_1.Logger(ChildAdapterService_1.name);
    constructor(aiService) {
        this.aiService = aiService;
    }
    async adapt(input) {
        this.logger.log(`Adapting content for age group: ${input.age_group}`);
        const guideline = AGE_GUIDELINES[input.age_group] ?? AGE_GUIDELINES['7-9'];
        const system = `You are a child language specialist. Rewrite story content to match a child's reading level.
${guideline}
Keep the meaning and story events identical — only adjust language complexity. Always respond with valid JSON.`;
        const user = `Adapt this content for a ${input.age_group} year old:

Narrative: "${input.narrative_text}"
Choice question: "${input.choice_prompt}"
Options: ${JSON.stringify(input.choice_options)}

Return JSON:
{
  "narrative_text": "adapted narrative",
  "choice_prompt": "adapted question",
  "choice_options": ["adapted option A", "adapted option B"]
}`;
        return this.aiService.chat(system, user, true);
    }
};
exports.ChildAdapterService = ChildAdapterService;
exports.ChildAdapterService = ChildAdapterService = ChildAdapterService_1 = __decorate([
    (0, common_1.Injectable)(),
    __metadata("design:paramtypes", [ai_service_1.AiService])
], ChildAdapterService);
//# sourceMappingURL=child-adapter.service.js.map