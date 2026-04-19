import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { SceneController } from './scene.controller';
import { SceneService } from './scene.service';
import { SceneSet } from './entities/scene-set.entity';
import { Scene } from './entities/scene.entity';
import { ParentDailyConfig } from '../config/entities/parent-daily-config.entity';

@Module({
  imports: [TypeOrmModule.forFeature([SceneSet, Scene, ParentDailyConfig])],
  controllers: [SceneController],
  providers: [SceneService],
  exports: [SceneService]
})
export class SceneModule {}
