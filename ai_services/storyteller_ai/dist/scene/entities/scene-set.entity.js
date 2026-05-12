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
exports.SceneSet = void 0;
const typeorm_1 = require("typeorm");
const scene_entity_1 = require("./scene.entity");
const parent_daily_config_entity_1 = require("../../config/entities/parent-daily-config.entity");
const generated_story_entity_1 = require("../../story/entities/generated-story.entity");
let SceneSet = class SceneSet {
    id;
    set_name;
    theme;
    value_tags;
    scene_count;
    species_compatibility;
    character_count_range;
    folder_path;
    created_at;
    is_active;
    scenes;
    parent_daily_configs;
    generated_stories;
};
exports.SceneSet = SceneSet;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], SceneSet.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Column)(),
    __metadata("design:type", String)
], SceneSet.prototype, "set_name", void 0);
__decorate([
    (0, typeorm_1.Column)(),
    __metadata("design:type", String)
], SceneSet.prototype, "theme", void 0);
__decorate([
    (0, typeorm_1.Column)('text', { array: true }),
    __metadata("design:type", Array)
], SceneSet.prototype, "value_tags", void 0);
__decorate([
    (0, typeorm_1.Column)('int'),
    __metadata("design:type", Number)
], SceneSet.prototype, "scene_count", void 0);
__decorate([
    (0, typeorm_1.Column)('jsonb'),
    __metadata("design:type", Object)
], SceneSet.prototype, "species_compatibility", void 0);
__decorate([
    (0, typeorm_1.Column)('jsonb'),
    __metadata("design:type", Object)
], SceneSet.prototype, "character_count_range", void 0);
__decorate([
    (0, typeorm_1.Column)(),
    __metadata("design:type", String)
], SceneSet.prototype, "folder_path", void 0);
__decorate([
    (0, typeorm_1.CreateDateColumn)(),
    __metadata("design:type", Date)
], SceneSet.prototype, "created_at", void 0);
__decorate([
    (0, typeorm_1.Column)({ default: true }),
    __metadata("design:type", Boolean)
], SceneSet.prototype, "is_active", void 0);
__decorate([
    (0, typeorm_1.OneToMany)(() => scene_entity_1.Scene, scene => scene.scene_set),
    __metadata("design:type", Array)
], SceneSet.prototype, "scenes", void 0);
__decorate([
    (0, typeorm_1.OneToMany)(() => parent_daily_config_entity_1.ParentDailyConfig, config => config.selected_scene_set),
    __metadata("design:type", Array)
], SceneSet.prototype, "parent_daily_configs", void 0);
__decorate([
    (0, typeorm_1.OneToMany)(() => generated_story_entity_1.GeneratedStory, story => story.scene_set),
    __metadata("design:type", Array)
], SceneSet.prototype, "generated_stories", void 0);
exports.SceneSet = SceneSet = __decorate([
    (0, typeorm_1.Entity)('scene_sets')
], SceneSet);
//# sourceMappingURL=scene-set.entity.js.map