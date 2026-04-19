import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { ReflectionController } from './reflection.controller';
import { ReflectionService } from './reflection.service';
import { ChildReflection } from './entities/child-reflection.entity';
import { ConfigModule } from '../config/config.module';
import { SceneModule } from '../scene/scene.module';
import { StoryModule } from '../story/story.module';

@Module({
  imports: [
    TypeOrmModule.forFeature([ChildReflection]),
    ConfigModule,
    SceneModule,
    StoryModule
  ],
  controllers: [ReflectionController],
  providers: [ReflectionService]
})
export class ReflectionModule {}
