import { Module } from '@nestjs/common'
import { HttpModule } from '@nestjs/axios'
import { StoryAdminService } from './story-admin.service'
import { StoryAdminController } from './story-admin.controller'

@Module({
  imports: [HttpModule],
  controllers: [StoryAdminController],
  providers: [StoryAdminService],
})
export class StoryAdminModule {}
