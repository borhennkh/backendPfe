import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { SafetyController } from './safety.controller';
import { SafetyService } from './safety.service';
import { SpeciesSafetyOverride } from './entities/species-safety-override.entity';
import { PlaceSafetyOverride } from './entities/place-safety-override.entity';

@Module({
  imports: [TypeOrmModule.forFeature([SpeciesSafetyOverride, PlaceSafetyOverride])],
  controllers: [SafetyController],
  providers: [SafetyService],
  exports: [SafetyService]
})
export class SafetyModule {}
