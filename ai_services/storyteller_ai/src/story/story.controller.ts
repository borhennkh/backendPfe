import { Controller, Get, Param } from '@nestjs/common';
import { StoryService } from './story.service';

@Controller('story')
export class StoryController {
  constructor(private readonly storyService: StoryService) {}

  @Get('library/:childId')
  async getLibraryInfo(@Param('childId') childId: string) {
    return await this.storyService.getStoriesForChild(childId);
  }

  @Get(':id')
  async getStoryDetail(@Param('id') storyId: string) {
    return await this.storyService.getStoryDetail(storyId);
  }
}
