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
var ReflectionService_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.ReflectionService = void 0;
const common_1 = require("@nestjs/common");
const typeorm_1 = require("@nestjs/typeorm");
const typeorm_2 = require("typeorm");
const child_reflection_entity_1 = require("./entities/child-reflection.entity");
const config_service_1 = require("../config/config.service");
const scene_service_1 = require("../scene/scene.service");
const story_service_1 = require("../story/story.service");
const parent_daily_config_entity_1 = require("../config/entities/parent-daily-config.entity");
let ReflectionService = ReflectionService_1 = class ReflectionService {
    reflectionRepo;
    configService;
    sceneService;
    storyService;
    logger = new common_1.Logger(ReflectionService_1.name);
    constructor(reflectionRepo, configService, sceneService, storyService) {
        this.reflectionRepo = reflectionRepo;
        this.configService = configService;
        this.sceneService = sceneService;
        this.storyService = storyService;
    }
    async addReflection(data) {
        const reflection = this.reflectionRepo.create(data);
        await this.reflectionRepo.save(reflection);
        const configList = await this.reflectionRepo.manager.getRepository(parent_daily_config_entity_1.ParentDailyConfig).find({
            where: { id: data.config_id },
            relations: ['selected_scene_set', 'reflections']
        });
        if (configList.length > 0) {
            const config = configList[0];
            const sceneSet = config.selected_scene_set;
            this.logger.log(`Child created reflection ${reflection.id} for config ${config.id}. 
        Total: ${config.reflections.length} / ${sceneSet.scene_count}`);
            if (config.reflections.length >= sceneSet.scene_count) {
                const activeSetWithScenes = await this.sceneService.getActiveSceneSetForConfig(config.id);
                this.storyService.triggerGeneration(config, activeSetWithScenes).then(async (story) => {
                    config.status = 'completed';
                    await this.reflectionRepo.manager.getRepository(parent_daily_config_entity_1.ParentDailyConfig).save(config);
                    this.logger.log(`Story ${story.id} successfully generated and config completed.`);
                }).catch(err => {
                    this.logger.error(`AI Generation failed for config ${config.id}: ${err.message}`, err.stack);
                });
            }
        }
        return reflection;
    }
};
exports.ReflectionService = ReflectionService;
exports.ReflectionService = ReflectionService = ReflectionService_1 = __decorate([
    (0, common_1.Injectable)(),
    __param(0, (0, typeorm_1.InjectRepository)(child_reflection_entity_1.ChildReflection)),
    __metadata("design:paramtypes", [typeorm_2.Repository,
        config_service_1.ConfigService,
        scene_service_1.SceneService,
        story_service_1.StoryService])
], ReflectionService);
//# sourceMappingURL=reflection.service.js.map