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
var __param = (this && this.__param) || function (paramIndex, decorator) {
    return function (target, key) { decorator(target, key, paramIndex); }
};
var StoryService_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.StoryService = void 0;
const common_1 = require("@nestjs/common");
const typeorm_1 = require("@nestjs/typeorm");
const typeorm_2 = require("typeorm");
const generated_story_entity_1 = require("./entities/generated-story.entity");
const ai_service_1 = require("../ai/ai.service");
const safety_service_1 = require("../safety/safety.service");
let StoryService = StoryService_1 = class StoryService {
    storyRepo;
    aiService;
    safetyService;
    logger = new common_1.Logger(StoryService_1.name);
    constructor(storyRepo, aiService, safetyService) {
        this.storyRepo = storyRepo;
        this.aiService = aiService;
        this.safetyService = safetyService;
    }
    async triggerGeneration(config, sceneSet) {
        this.logger.log(`Triggering AI generation for config ${config.id}`);
        const speciesOverrides = await this.safetyService.getSpeciesOverrides(config.selected_species);
        const placeNames = sceneSet.scenes.map(s => s.setting_type);
        const placeOverrides = await this.safetyService.getPlaceOverrides(placeNames);
        const safetyOverrides = {
            species: speciesOverrides,
            places: placeOverrides
        };
        return await this.orchestrateGeneration(config, sceneSet, safetyOverrides);
    }
    async orchestrateGeneration(config, sceneSet, safetyOverrides) {
        const systemPrompt = `
You are a children's storyteller creating content for ages 5-8.
IMPORTANT: You must use ONLY the following definitions for characters and places. 
CHARACTER DEFINITIONS: ${JSON.stringify(safetyOverrides.species)}
PLACE DEFINITIONS: ${JSON.stringify(safetyOverrides.places)}
STORY VALUE TO EMPHASIZE: ${config.value_focus}
FORBIDDEN CONCEPTS: Never include violence, fear, death, or any dark themes.
OUTPUT FORMAT: You must return valid JSON only.
`;
        const userPrompt = `
Create a story with exactly ${sceneSet.scenes.length} sections.
Story Theme: ${sceneSet.theme}
Characters: ${config.character_count} characters of species ${config.selected_species.join(", ")}

Scene Structure:
${sceneSet.scenes.map(s => `Scene ${s.scene_order}: Setting is ${s.setting_type}. Key moment: ${s.narrative_anchor}`).join('\n')}

Return this exact JSON structure:
{
  "story_title": "A child-friendly, engaging title",
  "sections": [
    {
      "scene_id": "uuid",
      "section_title": "Short, inviting section name",
      "narrative": "The story text for this scene (150-200 words)"
    }
  ]
}`;
        const jsonOutput = await this.aiService.generateStory(systemPrompt, userPrompt);
        const story = this.storyRepo.create({
            child_id: config.child_id,
            config_id: config.id,
            scene_set_id: sceneSet.id,
            story_title: jsonOutput.story_title,
            story_content: jsonOutput
        });
        const savedStory = await this.storyRepo.save(story);
        config.status = 'completed';
        return savedStory;
    }
    async getStoriesForChild(childId) {
        return await this.storyRepo.find({
            where: { child_id: childId },
            select: ['id', 'story_title', 'created_at', 'last_accessed'],
            order: { created_at: 'DESC' }
        });
    }
    async getStoryDetail(storyId) {
        const story = await this.storyRepo.findOne({
            where: { id: storyId },
            relations: ['scene_set', 'scene_set.scenes']
        });
        if (story) {
            story.last_accessed = new Date();
            await this.storyRepo.save(story);
            if (story.scene_set && story.scene_set.scenes) {
                story.scene_set.scenes.sort((a, b) => a.scene_order - b.scene_order);
            }
        }
        return story;
    }
};
exports.StoryService = StoryService;
exports.StoryService = StoryService = StoryService_1 = __decorate([
    (0, common_1.Injectable)(),
    __param(0, (0, typeorm_1.InjectRepository)(generated_story_entity_1.GeneratedStory)),
    __metadata("design:paramtypes", [typeorm_2.Repository,
        ai_service_1.AiService,
        safety_service_1.SafetyService])
], StoryService);
//# sourceMappingURL=story.service.js.map