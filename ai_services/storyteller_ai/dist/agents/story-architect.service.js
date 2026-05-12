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
var StoryArchitectService_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.StoryArchitectService = void 0;
const common_1 = require("@nestjs/common");
const ai_service_1 = require("../ai/ai.service");
let StoryArchitectService = StoryArchitectService_1 = class StoryArchitectService {
    aiService;
    logger = new common_1.Logger(StoryArchitectService_1.name);
    constructor(aiService) {
        this.aiService = aiService;
    }
    async createBlueprint(input) {
        this.logger.log(`Creating story blueprint for theme: ${input.theme}`);
        const system = `You are a children's story architect. Design a 5-beat story structure that teaches a moral value in a safe, age-appropriate way.
The 5 beats must be in this exact order: encounter, obstacle, choice, consequence, resolution.
Always respond with valid JSON matching the schema exactly.`;
        const user = `Create a story blueprint with:
- Theme: ${input.theme}
- Species available: ${input.selected_species.join(', ')}
- Number of characters: ${input.character_count}
- Moral value to teach: ${input.value_focus}
- Target age group: ${input.age_group} years

Return JSON:
{
  "title": "story title",
  "characters": [{ "name": "...", "species": "...", "role": "protagonist|supporting", "traits": ["..."] }],
  "setting": "brief setting description",
  "moral_arc": "one sentence describing the moral journey",
  "beat_plans": [
    { "beat_number": 1, "beat_type": "encounter", "summary": "...", "emotional_tone": "..." },
    { "beat_number": 2, "beat_type": "obstacle", "summary": "...", "emotional_tone": "..." },
    { "beat_number": 3, "beat_type": "choice", "summary": "...", "emotional_tone": "..." },
    { "beat_number": 4, "beat_type": "consequence", "summary": "...", "emotional_tone": "..." },
    { "beat_number": 5, "beat_type": "resolution", "summary": "...", "emotional_tone": "..." }
  ]
}`;
        return this.aiService.chat(system, user, true);
    }
};
exports.StoryArchitectService = StoryArchitectService;
exports.StoryArchitectService = StoryArchitectService = StoryArchitectService_1 = __decorate([
    (0, common_1.Injectable)(),
    __metadata("design:paramtypes", [ai_service_1.AiService])
], StoryArchitectService);
//# sourceMappingURL=story-architect.service.js.map