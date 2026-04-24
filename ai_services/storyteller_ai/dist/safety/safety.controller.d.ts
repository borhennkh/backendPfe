import { SafetyService } from './safety.service';
import { PlaceSafetyOverride } from './entities/place-safety-override.entity';
import { SpeciesSafetyOverride } from './entities/species-safety-override.entity';
export declare class SafetyController {
    private readonly safetyService;
    constructor(safetyService: SafetyService);
    getAllPlaces(): Promise<PlaceSafetyOverride[]>;
    createPlace(data: Partial<PlaceSafetyOverride>): Promise<PlaceSafetyOverride>;
    getAllSpecies(): Promise<SpeciesSafetyOverride[]>;
    createSpecies(data: Partial<SpeciesSafetyOverride>): Promise<SpeciesSafetyOverride>;
}
