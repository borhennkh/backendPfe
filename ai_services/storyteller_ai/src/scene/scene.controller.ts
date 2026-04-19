import { Controller, Post, Param, Get } from '@nestjs/common';
import { SceneService } from './scene.service';

@Controller('scene')
export class SceneController {
  constructor(private readonly sceneService: SceneService) {}

  @Post('select/:configId')
  async selectSceneSet(@Param('configId') configId: string) {
    return await this.sceneService.selectDailySceneSet(configId);
  }

  @Get('active/:configId')
  async getActiveSceneSet(@Param('configId') configId: string) {
    return await this.sceneService.getActiveSceneSetForConfig(configId);
  }
}
