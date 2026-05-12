import { Repository } from 'typeorm';
import { SceneSet } from './entities/scene-set.entity';
import { ParentDailyConfig } from '../config/entities/parent-daily-config.entity';
export declare class SceneService {
    private sceneSetRepo;
    private configRepo;
    constructor(sceneSetRepo: Repository<SceneSet>, configRepo: Repository<ParentDailyConfig>);
    selectDailySceneSet(configId: string): Promise<SceneSet>;
    getActiveSceneSetForConfig(configId: string): Promise<SceneSet>;
}
