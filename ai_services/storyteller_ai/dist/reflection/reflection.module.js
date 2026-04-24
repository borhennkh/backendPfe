"use strict";
var __decorate = (this && this.__decorate) || function (decorators, target, key, desc) {
    var c = arguments.length, r = c < 3 ? target : desc === null ? desc = Object.getOwnPropertyDescriptor(target, key) : desc, d;
    if (typeof Reflect === "object" && typeof Reflect.decorate === "function") r = Reflect.decorate(decorators, target, key, desc);
    else for (var i = decorators.length - 1; i >= 0; i--) if (d = decorators[i]) r = (c < 3 ? d(r) : c > 3 ? d(target, key, r) : d(target, key)) || r;
    return c > 3 && r && Object.defineProperty(target, key, r), r;
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.ReflectionModule = void 0;
const common_1 = require("@nestjs/common");
const typeorm_1 = require("@nestjs/typeorm");
const reflection_controller_1 = require("./reflection.controller");
const reflection_service_1 = require("./reflection.service");
const child_reflection_entity_1 = require("./entities/child-reflection.entity");
const config_module_1 = require("../config/config.module");
const scene_module_1 = require("../scene/scene.module");
const story_module_1 = require("../story/story.module");
let ReflectionModule = class ReflectionModule {
};
exports.ReflectionModule = ReflectionModule;
exports.ReflectionModule = ReflectionModule = __decorate([
    (0, common_1.Module)({
        imports: [
            typeorm_1.TypeOrmModule.forFeature([child_reflection_entity_1.ChildReflection]),
            config_module_1.ConfigModule,
            scene_module_1.SceneModule,
            story_module_1.StoryModule
        ],
        controllers: [reflection_controller_1.ReflectionController],
        providers: [reflection_service_1.ReflectionService]
    })
], ReflectionModule);
//# sourceMappingURL=reflection.module.js.map