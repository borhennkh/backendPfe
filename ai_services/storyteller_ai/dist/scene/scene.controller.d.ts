import { SceneService } from './scene.service';
export declare class SceneController {
    private readonly sceneService;
    constructor(sceneService: SceneService);
    selectSceneSet(configId: string): Promise<import("./entities/scene-set.entity").SceneSet>;
    getActiveSceneSet(configId: string): Promise<import("./entities/scene-set.entity").SceneSet>;
}
