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
var OrchestratorController_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.OrchestratorController = void 0;
const common_1 = require("@nestjs/common");
const orchestrator_service_1 = require("./orchestrator.service");
let OrchestratorController = OrchestratorController_1 = class OrchestratorController {
    orchestratorService;
    logger = new common_1.Logger(OrchestratorController_1.name);
    constructor(orchestratorService) {
        this.orchestratorService = orchestratorService;
    }
    async createSession(body) {
        const session = await this.orchestratorService.startSession({
            config_id: body.config_id,
            child_id: body.child_id,
            theme: body.theme,
            selected_species: body.selected_species,
            character_count: body.character_count,
            value_focus: body.value_focus,
            age_group: body.age_group,
        });
        return {
            session_id: session.id,
            status: session.status,
            message: 'Story generation started. Poll GET /sessions/:id until status is "ready".',
        };
    }
    async getLatestByChild(childId) {
        const session = await this.orchestratorService.getLatestSessionByChild(childId);
        if (!session)
            return { session: null };
        return {
            session: {
                session_id: session.id,
                status: session.status,
                current_beat: session.current_beat,
                created_at: session.created_at,
                completed_at: session.completed_at ?? null,
            },
        };
    }
    async getSession(id) {
        const session = await this.orchestratorService.getSession(id);
        return {
            session_id: session.id,
            status: session.status,
            current_beat: session.current_beat,
            age_group: session.age_group,
            total_beats: session.beats.length,
            completed_at: session.completed_at ?? null,
            created_at: session.created_at,
        };
    }
    async getBeat(id, beatNumber) {
        const beat = await this.orchestratorService.getBeat(id, beatNumber);
        return beat;
    }
    async submitChoice(id, beatNumber, body) {
        const result = await this.orchestratorService.submitChoice(id, beatNumber, body.choice);
        return {
            recorded: true,
            completed: result.completed,
            next_beat_number: result.completed ? null : beatNumber + 1,
            next_beat: result.next_beat,
        };
    }
    async getWorldState(id) {
        return this.orchestratorService.getWorldState(id);
    }
};
exports.OrchestratorController = OrchestratorController;
__decorate([
    (0, common_1.Post)(),
    __param(0, (0, common_1.Body)()),
    __metadata("design:type", Function),
    __metadata("design:paramtypes", [Object]),
    __metadata("design:returntype", Promise)
], OrchestratorController.prototype, "createSession", null);
__decorate([
    (0, common_1.Get)('latest-by-child/:childId'),
    __param(0, (0, common_1.Param)('childId')),
    __metadata("design:type", Function),
    __metadata("design:paramtypes", [String]),
    __metadata("design:returntype", Promise)
], OrchestratorController.prototype, "getLatestByChild", null);
__decorate([
    (0, common_1.Get)(':id'),
    __param(0, (0, common_1.Param)('id')),
    __metadata("design:type", Function),
    __metadata("design:paramtypes", [String]),
    __metadata("design:returntype", Promise)
], OrchestratorController.prototype, "getSession", null);
__decorate([
    (0, common_1.Get)(':id/beats/:beatNumber'),
    __param(0, (0, common_1.Param)('id')),
    __param(1, (0, common_1.Param)('beatNumber', common_1.ParseIntPipe)),
    __metadata("design:type", Function),
    __metadata("design:paramtypes", [String, Number]),
    __metadata("design:returntype", Promise)
], OrchestratorController.prototype, "getBeat", null);
__decorate([
    (0, common_1.Post)(':id/beats/:beatNumber/choice'),
    __param(0, (0, common_1.Param)('id')),
    __param(1, (0, common_1.Param)('beatNumber', common_1.ParseIntPipe)),
    __param(2, (0, common_1.Body)()),
    __metadata("design:type", Function),
    __metadata("design:paramtypes", [String, Number, Object]),
    __metadata("design:returntype", Promise)
], OrchestratorController.prototype, "submitChoice", null);
__decorate([
    (0, common_1.Get)(':id/world-state'),
    __param(0, (0, common_1.Param)('id')),
    __metadata("design:type", Function),
    __metadata("design:paramtypes", [String]),
    __metadata("design:returntype", Promise)
], OrchestratorController.prototype, "getWorldState", null);
exports.OrchestratorController = OrchestratorController = OrchestratorController_1 = __decorate([
    (0, common_1.Controller)('sessions'),
    __metadata("design:paramtypes", [orchestrator_service_1.OrchestratorService])
], OrchestratorController);
//# sourceMappingURL=orchestrator.controller.js.map