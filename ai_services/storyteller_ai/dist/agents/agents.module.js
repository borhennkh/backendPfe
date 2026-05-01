"use strict";
var __decorate = (this && this.__decorate) || function (decorators, target, key, desc) {
    var c = arguments.length, r = c < 3 ? target : desc === null ? desc = Object.getOwnPropertyDescriptor(target, key) : desc, d;
    if (typeof Reflect === "object" && typeof Reflect.decorate === "function") r = Reflect.decorate(decorators, target, key, desc);
    else for (var i = decorators.length - 1; i >= 0; i--) if (d = decorators[i]) r = (c < 3 ? d(r) : c > 3 ? d(target, key, r) : d(target, key)) || r;
    return c > 3 && r && Object.defineProperty(target, key, r), r;
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.AgentsModule = void 0;
const common_1 = require("@nestjs/common");
const ai_module_1 = require("../ai/ai.module");
const story_architect_service_1 = require("./story-architect.service");
const narrative_writer_service_1 = require("./narrative-writer.service");
const scene_director_service_1 = require("./scene-director.service");
const safety_guardian_service_1 = require("./safety-guardian.service");
const child_adapter_service_1 = require("./child-adapter.service");
const memory_keeper_service_1 = require("./memory-keeper.service");
let AgentsModule = class AgentsModule {
};
exports.AgentsModule = AgentsModule;
exports.AgentsModule = AgentsModule = __decorate([
    (0, common_1.Module)({
        imports: [ai_module_1.AiModule],
        providers: [
            story_architect_service_1.StoryArchitectService,
            narrative_writer_service_1.NarrativeWriterService,
            scene_director_service_1.SceneDirectorService,
            safety_guardian_service_1.SafetyGuardianService,
            child_adapter_service_1.ChildAdapterService,
            memory_keeper_service_1.MemoryKeeperService,
        ],
        exports: [
            story_architect_service_1.StoryArchitectService,
            narrative_writer_service_1.NarrativeWriterService,
            scene_director_service_1.SceneDirectorService,
            safety_guardian_service_1.SafetyGuardianService,
            child_adapter_service_1.ChildAdapterService,
            memory_keeper_service_1.MemoryKeeperService,
        ],
    })
], AgentsModule);
//# sourceMappingURL=agents.module.js.map