import { Controller, Get, Post, Put, Delete, Param, Body, Query } from '@nestjs/common'
import { StoryAdminService } from './story-admin.service'

@Controller('admin/stories')
export class StoryAdminController {
  constructor(private storyAdminService: StoryAdminService) {}

  @Get()
  async listStories(@Query('limit') limit: number = 50, @Query('offset') offset: number = 0) {
    return this.storyAdminService.listStories(limit, offset)
  }

  @Get('flagged')
  async listFlaggedStories(@Query('limit') limit: number = 50) {
    return this.storyAdminService.listFlaggedStories(limit)
  }

  @Get('metrics')
  async getMetrics() {
    return this.storyAdminService.getMetrics()
  }

  @Get(':storyId')
  async getStory(@Param('storyId') storyId: string) {
    return this.storyAdminService.getStory(storyId)
  }

  @Put(':storyId')
  async updateStory(@Param('storyId') storyId: string, @Body() storyData: any) {
    return this.storyAdminService.updateStory(storyId, storyData)
  }

  @Delete(':storyId')
  async deleteStory(@Param('storyId') storyId: string) {
    return this.storyAdminService.deleteStory(storyId)
  }

  @Post(':storyId/flag')
  async flagStory(@Param('storyId') storyId: string, @Body() { reason }: any) {
    return this.storyAdminService.flagStory(storyId, reason)
  }

  @Post(':storyId/approve-flag')
  async approveFlaggedStory(@Param('storyId') storyId: string) {
    return this.storyAdminService.approveFlaggedStory(storyId)
  }

  @Post(':storyId/reject-flag')
  async rejectFlaggedStory(@Param('storyId') storyId: string, @Body() { reason }: any) {
    return this.storyAdminService.rejectFlaggedStory(storyId, reason)
  }
}
