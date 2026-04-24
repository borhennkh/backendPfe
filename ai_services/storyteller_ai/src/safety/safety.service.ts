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

  async getAllSpecies(): Promise<SpeciesSafetyOverride[]> {
    return await this.speciesRepo.find();
  }

  async getAllPlaces(): Promise<PlaceSafetyOverride[]> {
    return await this.placeRepo.find();
  }

  async createSpecies(data: Partial<SpeciesSafetyOverride>): Promise<SpeciesSafetyOverride> {
    const newSpecies = this.speciesRepo.create(data);
    return await this.speciesRepo.save(newSpecies);
  }

  async createPlace(data: Partial<PlaceSafetyOverride>): Promise<PlaceSafetyOverride> {
    const newPlace = this.placeRepo.create(data);
    return await this.placeRepo.save(newPlace);
  }
}
