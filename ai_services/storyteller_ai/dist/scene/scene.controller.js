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
exports.SceneController = void 0;
const common_1 = require("@nestjs/common");
const scene_service_1 = require("./scene.service");
let SceneController = class SceneController {
    sceneService;
    constructor(sceneService) {
        this.sceneService = sceneService;
    }
    async selectSceneSet(configId) {
        return await this.sceneService.selectDailySceneSet(configId);
    }
    async getActiveSceneSet(configId) {
        return await this.sceneService.getActiveSceneSetForConfig(configId);
    }
};
exports.SceneController = SceneController;
__decorate([
    (0, common_1.Post)('select/:configId'),
    __param(0, (0, common_1.Param)('configId')),
    __metadata("design:type", Function),
    __metadata("design:paramtypes", [String]),
    __metadata("design:returntype", Promise)
], SceneController.prototype, "selectSceneSet", null);
__decorate([
    (0, common_1.Get)('active/:configId'),
    __param(0, (0, common_1.Param)('configId')),
    __metadata("design:type", Function),
    __metadata("design:paramtypes", [String]),
    __metadata("design:returntype", Promise)
], SceneController.prototype, "getActiveSceneSet", null);
exports.SceneController = SceneController = __decorate([
    (0, common_1.Controller)('scene'),
    __metadata("design:paramtypes", [scene_service_1.SceneService])
], SceneController);
//# sourceMappingURL=scene.controller.js.map