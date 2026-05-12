import { Controller, Post, Body, Get, Param } from '@nestjs/common';
import { ConfigService } from './config.service';

@Controller('config')
export class ConfigController {
  constructor(private readonly configService: ConfigService) {}

  @Post()
  async createConfig(@Body() configData: any) {
    return await this.configService.createConfig(configData);
  }

  @Get('latest/:childId')
  async getLatestConfig(@Param('childId') childId: string) {
    return await this.configService.getLatestConfigForChild(childId);
  }
}
