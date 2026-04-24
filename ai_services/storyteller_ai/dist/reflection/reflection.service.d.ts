import { Repository } from 'typeorm';
import { ChildReflection } from './entities/child-reflection.entity';
import { ConfigService } from '../config/config.service';
import { SceneService } from '../scene/scene.service';
import { StoryService } from '../story/story.service';
export declare class ReflectionService {
    private reflectionRepo;
    private configService;
    private sceneService;
    private storyService;
    private readonly logger;
    constructor(reflectionRepo: Repository<ChildReflection>, configService: ConfigService, sceneService: SceneService, storyService: StoryService);
    addReflection(data: Partial<ChildReflection>): Promise<ChildReflection>;
}
