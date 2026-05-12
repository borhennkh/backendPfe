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
Object.defineProperty(exports, "__esModule", { value: true });
exports.SceneService = void 0;
const common_1 = require("@nestjs/common");
const typeorm_1 = require("@nestjs/typeorm");
const typeorm_2 = require("typeorm");
const scene_set_entity_1 = require("./entities/scene-set.entity");
const parent_daily_config_entity_1 = require("../config/entities/parent-daily-config.entity");
let SceneService = class SceneService {
    sceneSetRepo;
    configRepo;
    constructor(sceneSetRepo, configRepo) {
        this.sceneSetRepo = sceneSetRepo;
        this.configRepo = configRepo;
    }
    async selectDailySceneSet(configId) {
        const config = await this.configRepo.findOne({ where: { id: configId } });
        if (!config)
            throw new common_1.NotFoundException('Config not found');
        if (config.status !== 'pending')
            throw new common_1.BadRequestException('Config is already in progress or completed');
        const matchingSets = await this.sceneSetRepo.find({
            where: { theme: config.active_theme, is_active: true },
            relations: ['scenes']
        });
        if (!matchingSets.length)
            throw new common_1.NotFoundException('No matching Scene Set found for the selected theme');
        const selectedSet = matchingSets[0];
        config.selected_scene_set_id = selectedSet.id;
        config.status = 'in_progress';
        await this.configRepo.save(config);
        return selectedSet;
    }
    async getActiveSceneSetForConfig(configId) {
        const config = await this.configRepo.findOne({ where: { id: configId }, relations: ['selected_scene_set', 'selected_scene_set.scenes'] });
        if (!config || !config.selected_scene_set) {
            throw new common_1.NotFoundException('No active scene set for this config');
        }
        config.selected_scene_set.scenes.sort((a, b) => a.scene_order - b.scene_order);
        return config.selected_scene_set;
    }
};
exports.SceneService = SceneService;
exports.SceneService = SceneService = __decorate([
    (0, common_1.Injectable)(),
    __param(0, (0, typeorm_1.InjectRepository)(scene_set_entity_1.SceneSet)),
    __param(1, (0, typeorm_1.InjectRepository)(parent_daily_config_entity_1.ParentDailyConfig)),
    __metadata("design:paramtypes", [typeorm_2.Repository,
        typeorm_2.Repository])
], SceneService);
//# sourceMappingURL=scene.service.js.map