import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { WorldState } from './entities/world-state.entity';

@Module({
  imports: [TypeOrmModule.forFeature([WorldState])],
  exports: [TypeOrmModule],
})
export class WorldStateModule {}
