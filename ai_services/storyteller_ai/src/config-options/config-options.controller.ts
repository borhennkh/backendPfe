import { Controller, Get } from '@nestjs/common';
import { ConfigOptionsService } from './config-options.service';

@Controller('config-options')
export class ConfigOptionsController {
  constructor(private readonly configOptionsService: ConfigOptionsService) {}

  @Get()
  getAll() {
    return this.configOptionsService.getAll();
  }
}
