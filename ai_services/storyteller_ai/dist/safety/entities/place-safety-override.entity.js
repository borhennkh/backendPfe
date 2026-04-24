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
exports.PlaceSafetyOverride = void 0;
const typeorm_1 = require("typeorm");
let PlaceSafetyOverride = class PlaceSafetyOverride {
    id;
    place_name;
    display_name;
    child_safe_definition;
    forbidden_concepts;
    created_at;
};
exports.PlaceSafetyOverride = PlaceSafetyOverride;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], PlaceSafetyOverride.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Column)({ unique: true }),
    __metadata("design:type", String)
], PlaceSafetyOverride.prototype, "place_name", void 0);
__decorate([
    (0, typeorm_1.Column)(),
    __metadata("design:type", String)
], PlaceSafetyOverride.prototype, "display_name", void 0);
__decorate([
    (0, typeorm_1.Column)('text'),
    __metadata("design:type", String)
], PlaceSafetyOverride.prototype, "child_safe_definition", void 0);
__decorate([
    (0, typeorm_1.Column)('text', { array: true }),
    __metadata("design:type", Array)
], PlaceSafetyOverride.prototype, "forbidden_concepts", void 0);
__decorate([
    (0, typeorm_1.CreateDateColumn)(),
    __metadata("design:type", Date)
], PlaceSafetyOverride.prototype, "created_at", void 0);
exports.PlaceSafetyOverride = PlaceSafetyOverride = __decorate([
    (0, typeorm_1.Entity)('places_safety_overrides')
], PlaceSafetyOverride);
//# sourceMappingURL=place-safety-override.entity.js.map