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
exports.SafetyService = void 0;
const common_1 = require("@nestjs/common");
const typeorm_1 = require("@nestjs/typeorm");
const typeorm_2 = require("typeorm");
const species_safety_override_entity_1 = require("./entities/species-safety-override.entity");
const place_safety_override_entity_1 = require("./entities/place-safety-override.entity");
let SafetyService = class SafetyService {
    speciesRepo;
    placeRepo;
    constructor(speciesRepo, placeRepo) {
        this.speciesRepo = speciesRepo;
        this.placeRepo = placeRepo;
    }
    async getSpeciesOverrides(speciesNames) {
        if (!speciesNames || speciesNames.length === 0)
            return [];
        return await this.speciesRepo.find({
            where: { species_name: (0, typeorm_2.In)(speciesNames) }
        });
    }
    async getPlaceOverrides(placeNames) {
        if (!placeNames || placeNames.length === 0)
            return [];
        return await this.placeRepo.find({
            where: { place_name: (0, typeorm_2.In)(placeNames) }
        });
    }
    async getAllSpecies() {
        return await this.speciesRepo.find();
    }
    async getAllPlaces() {
        return await this.placeRepo.find();
    }
    async createSpecies(data) {
        const newSpecies = this.speciesRepo.create(data);
        return await this.speciesRepo.save(newSpecies);
    }
    async createPlace(data) {
        const newPlace = this.placeRepo.create(data);
        return await this.placeRepo.save(newPlace);
    }
};
exports.SafetyService = SafetyService;
exports.SafetyService = SafetyService = __decorate([
    (0, common_1.Injectable)(),
    __param(0, (0, typeorm_1.InjectRepository)(species_safety_override_entity_1.SpeciesSafetyOverride)),
    __param(1, (0, typeorm_1.InjectRepository)(place_safety_override_entity_1.PlaceSafetyOverride)),
    __metadata("design:paramtypes", [typeorm_2.Repository,
        typeorm_2.Repository])
], SafetyService);
//# sourceMappingURL=safety.service.js.map