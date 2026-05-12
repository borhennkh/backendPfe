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
exports.SpeciesSafetyOverride = void 0;
const typeorm_1 = require("typeorm");
let SpeciesSafetyOverride = class SpeciesSafetyOverride {
    id;
    species_name;
    display_name;
    child_safe_definition;
    appearance_traits;
    behavior_traits;
    forbidden_concepts;
    recommended_lesson;
    created_at;
};
exports.SpeciesSafetyOverride = SpeciesSafetyOverride;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], SpeciesSafetyOverride.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Column)({ unique: true }),
    __metadata("design:type", String)
], SpeciesSafetyOverride.prototype, "species_name", void 0);
__decorate([
    (0, typeorm_1.Column)(),
    __metadata("design:type", String)
], SpeciesSafetyOverride.prototype, "display_name", void 0);
__decorate([
    (0, typeorm_1.Column)('text'),
    __metadata("design:type", String)
], SpeciesSafetyOverride.prototype, "child_safe_definition", void 0);
__decorate([
    (0, typeorm_1.Column)('text', { array: true }),
    __metadata("design:type", Array)
], SpeciesSafetyOverride.prototype, "appearance_traits", void 0);
__decorate([
    (0, typeorm_1.Column)('text', { array: true }),
    __metadata("design:type", Array)
], SpeciesSafetyOverride.prototype, "behavior_traits", void 0);
__decorate([
    (0, typeorm_1.Column)('text', { array: true }),
    __metadata("design:type", Array)
], SpeciesSafetyOverride.prototype, "forbidden_concepts", void 0);
__decorate([
    (0, typeorm_1.Column)('text'),
    __metadata("design:type", String)
], SpeciesSafetyOverride.prototype, "recommended_lesson", void 0);
__decorate([
    (0, typeorm_1.CreateDateColumn)(),
    __metadata("design:type", Date)
], SpeciesSafetyOverride.prototype, "created_at", void 0);
exports.SpeciesSafetyOverride = SpeciesSafetyOverride = __decorate([
    (0, typeorm_1.Entity)('species_safety_overrides')
], SpeciesSafetyOverride);
//# sourceMappingURL=species-safety-override.entity.js.map