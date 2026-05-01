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
exports.StorySession = void 0;
const typeorm_1 = require("typeorm");
const parent_daily_config_entity_1 = require("../../config/entities/parent-daily-config.entity");
const world_state_entity_1 = require("../../world-state/entities/world-state.entity");
let StorySession = class StorySession {
    id;
    config_id;
    child_id;
    age_group;
    status;
    current_beat;
    beats;
    config;
    world_state;
    created_at;
    completed_at;
};
exports.StorySession = StorySession;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], StorySession.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Column)('uuid'),
    __metadata("design:type", String)
], StorySession.prototype, "config_id", void 0);
__decorate([
    (0, typeorm_1.Column)('uuid'),
    __metadata("design:type", String)
], StorySession.prototype, "child_id", void 0);
__decorate([
    (0, typeorm_1.Column)(),
    __metadata("design:type", String)
], StorySession.prototype, "age_group", void 0);
__decorate([
    (0, typeorm_1.Column)({ default: 'generating' }),
    __metadata("design:type", String)
], StorySession.prototype, "status", void 0);
__decorate([
    (0, typeorm_1.Column)({ default: 1 }),
    __metadata("design:type", Number)
], StorySession.prototype, "current_beat", void 0);
__decorate([
    (0, typeorm_1.Column)('jsonb', { default: [] }),
    __metadata("design:type", Array)
], StorySession.prototype, "beats", void 0);
__decorate([
    (0, typeorm_1.ManyToOne)(() => parent_daily_config_entity_1.ParentDailyConfig, config => config.story_sessions),
    (0, typeorm_1.JoinColumn)({ name: 'config_id' }),
    __metadata("design:type", parent_daily_config_entity_1.ParentDailyConfig)
], StorySession.prototype, "config", void 0);
__decorate([
    (0, typeorm_1.OneToOne)(() => world_state_entity_1.WorldState, worldState => worldState.session, { cascade: true }),
    __metadata("design:type", world_state_entity_1.WorldState)
], StorySession.prototype, "world_state", void 0);
__decorate([
    (0, typeorm_1.CreateDateColumn)(),
    __metadata("design:type", Date)
], StorySession.prototype, "created_at", void 0);
__decorate([
    (0, typeorm_1.Column)('timestamp', { nullable: true }),
    __metadata("design:type", Date)
], StorySession.prototype, "completed_at", void 0);
exports.StorySession = StorySession = __decorate([
    (0, typeorm_1.Entity)('story_sessions')
], StorySession);
//# sourceMappingURL=story-session.entity.js.map