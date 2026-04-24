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
exports.GeneratedStory = void 0;
const typeorm_1 = require("typeorm");
const parent_daily_config_entity_1 = require("../../config/entities/parent-daily-config.entity");
const scene_set_entity_1 = require("../../scene/entities/scene-set.entity");
let GeneratedStory = class GeneratedStory {
    id;
    child_id;
    config_id;
    config;
    scene_set_id;
    scene_set;
    story_title;
    story_content;
    created_at;
    last_accessed;
};
exports.GeneratedStory = GeneratedStory;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], GeneratedStory.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Column)('uuid'),
    __metadata("design:type", String)
], GeneratedStory.prototype, "child_id", void 0);
__decorate([
    (0, typeorm_1.Column)('uuid'),
    __metadata("design:type", String)
], GeneratedStory.prototype, "config_id", void 0);
__decorate([
    (0, typeorm_1.ManyToOne)(() => parent_daily_config_entity_1.ParentDailyConfig, config => config.generated_stories),
    (0, typeorm_1.JoinColumn)({ name: 'config_id' }),
    __metadata("design:type", parent_daily_config_entity_1.ParentDailyConfig)
], GeneratedStory.prototype, "config", void 0);
__decorate([
    (0, typeorm_1.Column)('uuid'),
    __metadata("design:type", String)
], GeneratedStory.prototype, "scene_set_id", void 0);
__decorate([
    (0, typeorm_1.ManyToOne)(() => scene_set_entity_1.SceneSet, set => set.generated_stories),
    (0, typeorm_1.JoinColumn)({ name: 'scene_set_id' }),
    __metadata("design:type", scene_set_entity_1.SceneSet)
], GeneratedStory.prototype, "scene_set", void 0);
__decorate([
    (0, typeorm_1.Column)(),
    __metadata("design:type", String)
], GeneratedStory.prototype, "story_title", void 0);
__decorate([
    (0, typeorm_1.Column)('jsonb'),
    __metadata("design:type", Object)
], GeneratedStory.prototype, "story_content", void 0);
__decorate([
    (0, typeorm_1.CreateDateColumn)(),
    __metadata("design:type", Date)
], GeneratedStory.prototype, "created_at", void 0);
__decorate([
    (0, typeorm_1.Column)('timestamp', { nullable: true }),
    __metadata("design:type", Date)
], GeneratedStory.prototype, "last_accessed", void 0);
exports.GeneratedStory = GeneratedStory = __decorate([
    (0, typeorm_1.Entity)('generated_stories')
], GeneratedStory);
//# sourceMappingURL=generated-story.entity.js.map