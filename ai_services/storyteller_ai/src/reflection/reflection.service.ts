import { Injectable, Logger } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { ChildReflection } from './entities/child-reflection.entity';
import { ConfigService } from '../config/config.service';
import { SceneService } from '../scene/scene.service';
import { StoryService } from '../story/story.service';
import { ParentDailyConfig } from '../config/entities/parent-daily-config.entity';

@Injectable()
export class ReflectionService {
  private readonly logger = new Logger(ReflectionService.name);

  constructor(
    @InjectRepository(ChildReflection) private reflectionRepo: Repository<ChildReflection>,
    private configService: ConfigService,
    private sceneService: SceneService,
    private storyService: StoryService
  ) {}

  async addReflection(data: Partial<ChildReflection>) {
    // 1. Save Reflection
    const reflection = this.reflectionRepo.create(data);
    await this.reflectionRepo.save(reflection);

    // 2. Check if we have gathered all reflections for the Scene Set
    // We need to carefully fetch the config and the scene count
    const configList = await this.reflectionRepo.manager.getRepository(ParentDailyConfig).find({
        where: { id: data.config_id },
        relations: ['selected_scene_set', 'reflections']
    });

    if (configList.length > 0) {
      const config = configList[0];
      const sceneSet = config.selected_scene_set;
      
      this.logger.log(`Child created reflection ${reflection.id} for config ${config.id}. 
        Total: ${config.reflections.length} / ${sceneSet.scene_count}`);

      if (config.reflections.length >= sceneSet.scene_count) {
         // Trigger AI Generation ONCE
         // get Active Scene Set with its scenes
         const activeSetWithScenes = await this.sceneService.getActiveSceneSetForConfig(config.id);
         
         // Trigger AI in background so we don't block the reflection response
         this.storyService.triggerGeneration(config, activeSetWithScenes).then(async (story) => {
             // Save config as completed
             config.status = 'completed';
             await this.reflectionRepo.manager.getRepository(ParentDailyConfig).save(config);
             this.logger.log(`Story ${story.id} successfully generated and config completed.`);
         }).catch(err => {
             this.logger.error(`AI Generation failed for config ${config.id}: ${err.message}`, err.stack);
         });
      }
    }

    return reflection;
  }
}
