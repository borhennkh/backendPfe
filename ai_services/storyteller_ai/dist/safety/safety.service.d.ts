import { Repository } from 'typeorm';
import { SpeciesSafetyOverride } from './entities/species-safety-override.entity';
import { PlaceSafetyOverride } from './entities/place-safety-override.entity';
export declare class SafetyService {
    private speciesRepo;
    private placeRepo;
    constructor(speciesRepo: Repository<SpeciesSafetyOverride>, placeRepo: Repository<PlaceSafetyOverride>);
    getSpeciesOverrides(speciesNames: string[]): Promise<SpeciesSafetyOverride[]>;
    getPlaceOverrides(placeNames: string[]): Promise<PlaceSafetyOverride[]>;
    getAllSpecies(): Promise<SpeciesSafetyOverride[]>;
    getAllPlaces(): Promise<PlaceSafetyOverride[]>;
    createSpecies(data: Partial<SpeciesSafetyOverride>): Promise<SpeciesSafetyOverride>;
    createPlace(data: Partial<PlaceSafetyOverride>): Promise<PlaceSafetyOverride>;
}
