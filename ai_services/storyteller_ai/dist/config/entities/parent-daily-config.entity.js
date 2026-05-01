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
exports.ParentDailyConfig = void 0;
const typeorm_1 = require("typeorm");
const scene_set_entity_1 = require("../../scene/entities/scene-set.entity");
const child_reflection_entity_1 = require("../../reflection/entities/child-reflection.entity");
const generated_story_entity_1 = require("../../story/entities/generated-story.entity");
const story_session_entity_1 = require("../../session/entities/story-session.entity");
let ParentDailyConfig = class ParentDailyConfig {
    id;
    parent_id;
    child_id;
    config_date;
    active_theme;
    selected_species;
    character_count;
    value_focus;
    age_group;
    status;
    selected_scene_set_id;
    selected_scene_set;
    created_at;
    reflections;
    generated_stories;
    story_sessions;
};
exports.ParentDailyConfig = ParentDailyConfig;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], ParentDailyConfig.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Column)('uuid'),
    __metadata("design:type", String)
], ParentDailyConfig.prototype, "parent_id", void 0);
__decorate([
    (0, typeorm_1.Column)('uuid'),
    __metadata("design:type", String)
], ParentDailyConfig.prototype, "child_id", void 0);
__decorate([
    (0, typeorm_1.Column)('date'),
    __metadata("design:type", Date)
], ParentDailyConfig.prototype, "config_date", void 0);
__decorate([
    (0, typeorm_1.Column)(),
    __metadata("design:type", String)
], ParentDailyConfig.prototype, "active_theme", void 0);
__decorate([
    (0, typeorm_1.Column)('text', { array: true }),
    __metadata("design:type", Array)
], ParentDailyConfig.prototype, "selected_species", void 0);
__decorate([
    (0, typeorm_1.Column)('int'),
    __metadata("design:type", Number)
], ParentDailyConfig.prototype, "character_count", void 0);
__decorate([
    (0, typeorm_1.Column)(),
    __metadata("design:type", String)
], ParentDailyConfig.prototype, "value_focus", void 0);
__decorate([
    (0, typeorm_1.Column)({ default: '4-6' }),
    __metadata("design:type", String)
], ParentDailyConfig.prototype, "age_group", void 0);
__decorate([
    (0, typeorm_1.Column)({ default: 'pending' }),
    __metadata("design:type", String)
], ParentDailyConfig.prototype, "status", void 0);
__decorate([
    (0, typeorm_1.Column)('uuid', { nullable: true }),
    __metadata("design:type", String)
], ParentDailyConfig.prototype, "selected_scene_set_id", void 0);
__decorate([
    (0, typeorm_1.ManyToOne)(() => scene_set_entity_1.SceneSet, set => set.parent_daily_configs),
    (0, typeorm_1.JoinColumn)({ name: 'selected_scene_set_id' }),
    __metadata("design:type", scene_set_entity_1.SceneSet)
], ParentDailyConfig.prototype, "selected_scene_set", void 0);
__decorate([
    (0, typeorm_1.CreateDateColumn)(),
    __metadata("design:type", Date)
], ParentDailyConfig.prototype, "created_at", void 0);
__decorate([
    (0, typeorm_1.OneToMany)(() => child_reflection_entity_1.ChildReflection, ref => ref.config),
    __metadata("design:type", Array)
], ParentDailyConfig.prototype, "reflections", void 0);
__decorate([
    (0, typeorm_1.OneToMany)(() => generated_story_entity_1.GeneratedStory, story => story.config),
    __metadata("design:type", Array)
], ParentDailyConfig.prototype, "generated_stories", void 0);
__decorate([
    (0, typeorm_1.OneToMany)(() => story_session_entity_1.StorySession, session => session.config),
    __metadata("design:type", Array)
], ParentDailyConfig.prototype, "story_sessions", void 0);
exports.ParentDailyConfig = ParentDailyConfig = __decorate([
    (0, typeorm_1.Entity)('parent_daily_configs')
], ParentDailyConfig);
//# sourceMappingURL=parent-daily-config.entity.js.map