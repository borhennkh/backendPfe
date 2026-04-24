import { Controller, Get, Post, Body } from '@nestjs/common';
import { SafetyService } from './safety.service';
import { PlaceSafetyOverride } from './entities/place-safety-override.entity';
import { SpeciesSafetyOverride } from './entities/species-safety-override.entity';

@Controller('safety')
export class SafetyController {
  constructor(private readonly safetyService: SafetyService) {}

  @Get('places')
  async getAllPlaces(): Promise<PlaceSafetyOverride[]> {
    return this.safetyService.getAllPlaces();
  }

  @Post('places')
  async createPlace(@Body() data: Partial<PlaceSafetyOverride>): Promise<PlaceSafetyOverride> {
    return this.safetyService.createPlace(data);
  }

  @Get('species')
  async getAllSpecies(): Promise<SpeciesSafetyOverride[]> {
    return this.safetyService.getAllSpecies();
  }

  @Post('species')
  async createSpecies(@Body() data: Partial<SpeciesSafetyOverride>): Promise<SpeciesSafetyOverride> {
    return this.safetyService.createSpecies(data);
  }
}
