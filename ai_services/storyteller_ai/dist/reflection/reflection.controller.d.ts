import { ReflectionService } from './reflection.service';
export declare class ReflectionController {
    private readonly reflectionService;
    constructor(reflectionService: ReflectionService);
    saveReflection(reflectionData: any): Promise<import("./entities/child-reflection.entity").ChildReflection>;
}
