"use strict";
var __decorate = (this && this.__decorate) || function (decorators, target, key, desc) {
    var c = arguments.length, r = c < 3 ? target : desc === null ? desc = Object.getOwnPropertyDescriptor(target, key) : desc, d;
    if (typeof Reflect === "object" && typeof Reflect.decorate === "function") r = Reflect.decorate(decorators, target, key, desc);
    else for (var i = decorators.length - 1; i >= 0; i--) if (d = decorators[i]) r = (c < 3 ? d(r) : c > 3 ? d(target, key, r) : d(target, key)) || r;
    return c > 3 && r && Object.defineProperty(target, key, r), r;
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.SafetyModule = void 0;
const common_1 = require("@nestjs/common");
const typeorm_1 = require("@nestjs/typeorm");
const safety_controller_1 = require("./safety.controller");
const safety_service_1 = require("./safety.service");
const species_safety_override_entity_1 = require("./entities/species-safety-override.entity");
const place_safety_override_entity_1 = require("./entities/place-safety-override.entity");
let SafetyModule = class SafetyModule {
};
exports.SafetyModule = SafetyModule;
exports.SafetyModule = SafetyModule = __decorate([
    (0, common_1.Module)({
        imports: [typeorm_1.TypeOrmModule.forFeature([species_safety_override_entity_1.SpeciesSafetyOverride, place_safety_override_entity_1.PlaceSafetyOverride])],
        controllers: [safety_controller_1.SafetyController],
        providers: [safety_service_1.SafetyService],
        exports: [safety_service_1.SafetyService]
    })
], SafetyModule);
//# sourceMappingURL=safety.module.js.map