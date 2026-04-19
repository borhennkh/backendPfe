import { Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository, In } from 'typeorm';
import { SpeciesSafetyOverride } from './entities/species-safety-override.entity';
import { PlaceSafetyOverride } from './entities/place-safety-override.entity';

@Injectable()
export class SafetyService {
  constructor(
    @InjectRepository(SpeciesSafetyOverride) private speciesRepo: Repository<SpeciesSafetyOverride>,
    @InjectRepository(PlaceSafetyOverride) private placeRepo: Repository<PlaceSafetyOverride>
  ) {}

  async getSpeciesOverrides(speciesNames: string[]): Promise<SpeciesSafetyOverride[]> {
    if (!speciesNames || speciesNames.length === 0) return [];
    return await this.speciesRepo.find({
      where: { species_name: In(speciesNames) }
    });
  }

  async getPlaceOverrides(placeNames: string[]): Promise<PlaceSafetyOverride[]> {
    if (!placeNames || placeNames.length === 0) return [];
    return await this.placeRepo.find({
      where: { place_name: In(placeNames) }
    });
  }
}
