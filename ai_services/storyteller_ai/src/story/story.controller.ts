import { Controller, Get, Param, Query } from '@nestjs/common';
import { StoryService } from './story.service';

@Controller('story')
export class StoryController {
  constructor(private readonly storyService: StoryService) {}

  // Admin: all classic stories across every child. Declared before ':id' so
  // the literal segment isn't swallowed by the param route.
  @Get('all')
  async getAllStories(
    @Query('limit') limit?: string,
    @Query('offset') offset?: string,
  ) {
    return await this.storyService.getAllStories(
      limit ? Number(limit) : 50,
      offset ? Number(offset) : 0,
    );
  }

  @Get('library/:childId')
  async getLibraryInfo(@Param('childId') childId: string) {
    return await this.storyService.getStoriesForChild(childId);
  }

  @Get(':id')
  async getStoryDetail(@Param('id') storyId: string) {
    return await this.storyService.getStoryDetail(storyId);
  }
}
