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
var NarrativeWriterService_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.NarrativeWriterService = void 0;
const common_1 = require("@nestjs/common");
const ai_service_1 = require("../ai/ai.service");
let NarrativeWriterService = NarrativeWriterService_1 = class NarrativeWriterService {
    aiService;
    logger = new common_1.Logger(NarrativeWriterService_1.name);
    constructor(aiService) {
        this.aiService = aiService;
    }
    async writeBeat(input) {
        this.logger.log(`Writing beat ${input.beat_plan.beat_number}: ${input.beat_plan.beat_type}`);
        const characterSummary = input.characters
            .map(c => `${c.name} the ${c.species} (${c.role})`)
            .join(', ');
        const system = `You are a children's story writer. Write engaging, age-appropriate story content.
Keep sentences short and vivid. Avoid scary, violent, or adult themes.
Always respond with valid JSON.`;
        const user = `Write story content for beat ${input.beat_plan.beat_number}/5.

Story context:
- Characters: ${characterSummary}
- Setting: ${input.setting}
- Story so far: ${input.plot_so_far || 'This is the beginning.'}
- Previous choices: ${input.child_choices.length ? input.child_choices.join('; ') : 'none yet'}
- This beat: ${input.beat_plan.summary}
- Emotional tone: ${input.beat_plan.emotional_tone}
- Value to reinforce: ${input.value_focus}
- Age group: ${input.age_group} years

${input.beat_plan.beat_type !== 'resolution' ? `Also write a choice question and 2 options that let the child guide the story forward.` : `Write a satisfying conclusion. No choice needed for the final beat.`}

Return JSON:
{
  "narrative_text": "2-3 short paragraphs of story text",
  "choice_prompt": "question for the child (empty string if beat 5)",
  "choice_options": ["option A", "option B"] (empty array if beat 5)
}`;
        return this.aiService.chat(system, user, true);
    }
};
exports.NarrativeWriterService = NarrativeWriterService;
exports.NarrativeWriterService = NarrativeWriterService = NarrativeWriterService_1 = __decorate([
    (0, common_1.Injectable)(),
    __metadata("design:paramtypes", [ai_service_1.AiService])
], NarrativeWriterService);
//# sourceMappingURL=narrative-writer.service.js.map