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
exports.SafetyController = void 0;
const common_1 = require("@nestjs/common");
const safety_service_1 = require("./safety.service");
let SafetyController = class SafetyController {
    safetyService;
    constructor(safetyService) {
        this.safetyService = safetyService;
    }
    async getAllPlaces() {
        return this.safetyService.getAllPlaces();
    }
    async createPlace(data) {
        return this.safetyService.createPlace(data);
    }
    async getAllSpecies() {
        return this.safetyService.getAllSpecies();
    }
    async createSpecies(data) {
        return this.safetyService.createSpecies(data);
    }
};
exports.SafetyController = SafetyController;
__decorate([
    (0, common_1.Get)('places'),
    __metadata("design:type", Function),
    __metadata("design:paramtypes", []),
    __metadata("design:returntype", Promise)
], SafetyController.prototype, "getAllPlaces", null);
__decorate([
    (0, common_1.Post)('places'),
    __param(0, (0, common_1.Body)()),
    __metadata("design:type", Function),
    __metadata("design:paramtypes", [Object]),
    __metadata("design:returntype", Promise)
], SafetyController.prototype, "createPlace", null);
__decorate([
    (0, common_1.Get)('species'),
    __metadata("design:type", Function),
    __metadata("design:paramtypes", []),
    __metadata("design:returntype", Promise)
], SafetyController.prototype, "getAllSpecies", null);
__decorate([
    (0, common_1.Post)('species'),
    __param(0, (0, common_1.Body)()),
    __metadata("design:type", Function),
    __metadata("design:paramtypes", [Object]),
    __metadata("design:returntype", Promise)
], SafetyController.prototype, "createSpecies", null);
exports.SafetyController = SafetyController = __decorate([
    (0, common_1.Controller)('safety'),
    __metadata("design:paramtypes", [safety_service_1.SafetyService])
], SafetyController);
//# sourceMappingURL=safety.controller.js.map