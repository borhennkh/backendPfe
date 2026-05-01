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
var MemoryKeeperService_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.MemoryKeeperService = void 0;
const common_1 = require("@nestjs/common");
const ai_service_1 = require("../ai/ai.service");
let MemoryKeeperService = MemoryKeeperService_1 = class MemoryKeeperService {
    aiService;
    logger = new common_1.Logger(MemoryKeeperService_1.name);
    constructor(aiService) {
        this.aiService = aiService;
    }
    async updateState(input) {
        this.logger.log(`Updating world state after beat ${input.beat_number}`);
        const updated_child_choices = input.choice_made
            ? [...input.current_child_choices, `Beat ${input.beat_number}: ${input.choice_made}`]
            : [...input.current_child_choices];
        const system = `You are a story memory manager. Update the accumulated story context after each beat.
Keep plot_so_far concise (2-3 sentences max). Extract moral lessons demonstrated so far.
Always respond with valid JSON.`;
        const user = `Update story context after beat ${input.beat_number} (${input.beat_type}).

What happened: "${input.narrative_text.slice(0, 300)}"
Child chose: "${input.choice_made || 'final beat — no choice'}"
Previous plot summary: "${input.current_plot_so_far || 'none'}"
Previous moral lessons: ${JSON.stringify(input.current_moral_lessons)}
Value being taught: ${input.value_focus}

Return JSON:
{
  "plot_so_far": "updated 2-3 sentence plot summary including this beat",
  "moral_lessons": ["list of moral lessons demonstrated so far (max 3, build on previous list)"]
}`;
        const result = await this.aiService.chat(system, user, true);
        return {
            plot_so_far: result.plot_so_far,
            moral_lessons: result.moral_lessons,
            child_choices: updated_child_choices,
        };
    }
};
exports.MemoryKeeperService = MemoryKeeperService;
exports.MemoryKeeperService = MemoryKeeperService = MemoryKeeperService_1 = __decorate([
    (0, common_1.Injectable)(),
    __metadata("design:paramtypes", [ai_service_1.AiService])
], MemoryKeeperService);
//# sourceMappingURL=memory-keeper.service.js.map