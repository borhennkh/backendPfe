"use strict";
var __decorate = (this && this.__decorate) || function (decorators, target, key, desc) {
    var c = arguments.length, r = c < 3 ? target : desc === null ? desc = Object.getOwnPropertyDescriptor(target, key) : desc, d;
    if (typeof Reflect === "object" && typeof Reflect.decorate === "function") r = Reflect.decorate(decorators, target, key, desc);
    else for (var i = decorators.length - 1; i >= 0; i--) if (d = decorators[i]) r = (c < 3 ? d(r) : c > 3 ? d(target, key, r) : d(target, key)) || r;
    return c > 3 && r && Object.defineProperty(target, key, r), r;
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.StoryModule = void 0;
const common_1 = require("@nestjs/common");
const typeorm_1 = require("@nestjs/typeorm");
const story_controller_1 = require("./story.controller");
const story_service_1 = require("./story.service");
const generated_story_entity_1 = require("./entities/generated-story.entity");
const ai_module_1 = require("../ai/ai.module");
const safety_module_1 = require("../safety/safety.module");
let StoryModule = class StoryModule {
};
exports.StoryModule = StoryModule;
exports.StoryModule = StoryModule = __decorate([
    (0, common_1.Module)({
        imports: [typeorm_1.TypeOrmModule.forFeature([generated_story_entity_1.GeneratedStory]), ai_module_1.AiModule, safety_module_1.SafetyModule],
        controllers: [story_controller_1.StoryController],
        providers: [story_service_1.StoryService],
        exports: [story_service_1.StoryService]
    })
], StoryModule);
//# sourceMappingURL=story.module.js.map