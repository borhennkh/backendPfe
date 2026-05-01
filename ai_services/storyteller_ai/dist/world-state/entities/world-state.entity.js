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
exports.WorldState = void 0;
const typeorm_1 = require("typeorm");
const story_session_entity_1 = require("../../session/entities/story-session.entity");
let WorldState = class WorldState {
    id;
    session_id;
    theme;
    characters;
    setting;
    plot_so_far;
    child_choices;
    moral_lessons;
    session;
    updated_at;
};
exports.WorldState = WorldState;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], WorldState.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Column)('uuid'),
    __metadata("design:type", String)
], WorldState.prototype, "session_id", void 0);
__decorate([
    (0, typeorm_1.Column)(),
    __metadata("design:type", String)
], WorldState.prototype, "theme", void 0);
__decorate([
    (0, typeorm_1.Column)('jsonb', { default: [] }),
    __metadata("design:type", Array)
], WorldState.prototype, "characters", void 0);
__decorate([
    (0, typeorm_1.Column)({ default: '' }),
    __metadata("design:type", String)
], WorldState.prototype, "setting", void 0);
__decorate([
    (0, typeorm_1.Column)('text', { default: '' }),
    __metadata("design:type", String)
], WorldState.prototype, "plot_so_far", void 0);
__decorate([
    (0, typeorm_1.Column)('text', { array: true, default: [] }),
    __metadata("design:type", Array)
], WorldState.prototype, "child_choices", void 0);
__decorate([
    (0, typeorm_1.Column)('text', { array: true, default: [] }),
    __metadata("design:type", Array)
], WorldState.prototype, "moral_lessons", void 0);
__decorate([
    (0, typeorm_1.OneToOne)(() => story_session_entity_1.StorySession, session => session.world_state),
    (0, typeorm_1.JoinColumn)({ name: 'session_id' }),
    __metadata("design:type", story_session_entity_1.StorySession)
], WorldState.prototype, "session", void 0);
__decorate([
    (0, typeorm_1.UpdateDateColumn)(),
    __metadata("design:type", Date)
], WorldState.prototype, "updated_at", void 0);
exports.WorldState = WorldState = __decorate([
    (0, typeorm_1.Entity)('world_states')
], WorldState);
//# sourceMappingURL=world-state.entity.js.map