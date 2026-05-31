import { Controller, Get, Post, Query } from '@nestjs/common'
import { ContainerAdminService } from './container-admin.service'
import { Param } from '@nestjs/common'

@Controller('admin/containers')
export class ContainerAdminController {
  constructor(private containerAdminService: ContainerAdminService) {}

  @Get()
  async listContainers() {
    return this.containerAdminService.listContainers()
  }

  @Get('system/health')
  async getSystemHealth() {
    return this.containerAdminService.getSystemHealth()
  }

  @Get(':containerName/health')
  async getContainerHealth(@Param('containerName') containerName: string) {
    return this.containerAdminService.getContainerHealth(containerName)
  }

  @Post(':containerName/restart')
  async restartContainer(@Param('containerName') containerName: string) {
    return this.containerAdminService.restartContainer(containerName)
  }

  @Post(':containerName/stop')
  async stopContainer(@Param('containerName') containerName: string) {
    return this.containerAdminService.stopContainer(containerName)
  }

  @Post(':containerName/start')
  async startContainer(@Param('containerName') containerName: string) {
    return this.containerAdminService.startContainer(containerName)
  }

  @Get(':containerName/logs')
  async getContainerLogs(
    @Param('containerName') containerName: string,
    @Query('tail') tail: number = 50,
  ) {
    return this.containerAdminService.getContainerLogs(containerName, tail)
  }
}
