import { Controller, Post, Body } from '@nestjs/common';
import { ReflectionService } from './reflection.service';

@Controller('reflection')
export class ReflectionController {
  constructor(private readonly reflectionService: ReflectionService) {}

  @Post()
  async saveReflection(@Body() reflectionData: any) {
    return await this.reflectionService.addReflection(reflectionData);
  }
}
