"use strict";
var __decorate = (this && this.__decorate) || function (decorators, target, key, desc) {
    var c = arguments.length, r = c < 3 ? target : desc === null ? desc = Object.getOwnPropertyDescriptor(target, key) : desc, d;
    if (typeof Reflect === "object" && typeof Reflect.decorate === "function") r = Reflect.decorate(decorators, target, key, desc);
    else for (var i = decorators.length - 1; i >= 0; i--) if (d = decorators[i]) r = (c < 3 ? d(r) : c > 3 ? d(target, key, r) : d(target, key)) || r;
    return c > 3 && r && Object.defineProperty(target, key, r), r;
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.SceneModule = void 0;
const common_1 = require("@nestjs/common");
const typeorm_1 = require("@nestjs/typeorm");
const scene_controller_1 = require("./scene.controller");
const scene_service_1 = require("./scene.service");
const scene_set_entity_1 = require("./entities/scene-set.entity");
const scene_entity_1 = require("./entities/scene.entity");
const parent_daily_config_entity_1 = require("../config/entities/parent-daily-config.entity");
let SceneModule = class SceneModule {
};
exports.SceneModule = SceneModule;
exports.SceneModule = SceneModule = __decorate([
    (0, common_1.Module)({
        imports: [typeorm_1.TypeOrmModule.forFeature([scene_set_entity_1.SceneSet, scene_entity_1.Scene, parent_daily_config_entity_1.ParentDailyConfig])],
        controllers: [scene_controller_1.SceneController],
        providers: [scene_service_1.SceneService],
        exports: [scene_service_1.SceneService]
    })
], SceneModule);
//# sourceMappingURL=scene.module.js.map