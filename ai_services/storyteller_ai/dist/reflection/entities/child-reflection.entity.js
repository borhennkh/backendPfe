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
Object.defineProperty(exports, "__esModule", { value: true });
exports.ChildReflection = void 0;
const typeorm_1 = require("typeorm");
const parent_daily_config_entity_1 = require("../../config/entities/parent-daily-config.entity");
const scene_entity_1 = require("../../scene/entities/scene.entity");
let ChildReflection = class ChildReflection {
    id;
    child_id;
    config_id;
    config;
    scene_id;
    scene;
    reflection_text;
    created_at;
};
exports.ChildReflection = ChildReflection;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], ChildReflection.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Column)('uuid'),
    __metadata("design:type", String)
], ChildReflection.prototype, "child_id", void 0);
__decorate([
    (0, typeorm_1.Column)('uuid'),
    __metadata("design:type", String)
], ChildReflection.prototype, "config_id", void 0);
__decorate([
    (0, typeorm_1.ManyToOne)(() => parent_daily_config_entity_1.ParentDailyConfig, config => config.reflections),
    (0, typeorm_1.JoinColumn)({ name: 'config_id' }),
    __metadata("design:type", parent_daily_config_entity_1.ParentDailyConfig)
], ChildReflection.prototype, "config", void 0);
__decorate([
    (0, typeorm_1.Column)('uuid'),
    __metadata("design:type", String)
], ChildReflection.prototype, "scene_id", void 0);
__decorate([
    (0, typeorm_1.ManyToOne)(() => scene_entity_1.Scene, scene => scene.reflections),
    (0, typeorm_1.JoinColumn)({ name: 'scene_id' }),
    __metadata("design:type", scene_entity_1.Scene)
], ChildReflection.prototype, "scene", void 0);
__decorate([
    (0, typeorm_1.Column)('text'),
    __metadata("design:type", String)
], ChildReflection.prototype, "reflection_text", void 0);
__decorate([
    (0, typeorm_1.CreateDateColumn)(),
    __metadata("design:type", Date)
], ChildReflection.prototype, "created_at", void 0);
exports.ChildReflection = ChildReflection = __decorate([
    (0, typeorm_1.Entity)('child_reflections')
], ChildReflection);
//# sourceMappingURL=child-reflection.entity.js.map