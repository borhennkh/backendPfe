import { StoryService } from './story.service';
export declare class StoryController {
    private readonly storyService;
    constructor(storyService: StoryService);
    getLibraryInfo(childId: string): Promise<import("./entities/generated-story.entity").GeneratedStory[]>;
    getStoryDetail(storyId: string): Promise<import("./entities/generated-story.entity").GeneratedStory | null>;
}
