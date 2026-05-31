import { Controller, Get, Post, Put, Delete, Param, Body, Query } from '@nestjs/common'
import { MonitoringAdminService } from './monitoring-admin.service'

@Controller('admin/monitoring')
export class MonitoringAdminController {
  constructor(private monitoringAdminService: MonitoringAdminService) {}

  // Paired Devices
  @Get('devices')
  async listPairedDevices(@Query('limit') limit: number = 50) {
    return this.monitoringAdminService.listPairedDevices(limit)
  }

  @Get('devices/:deviceId')
  async getDeviceDetails(@Param('deviceId') deviceId: string) {
    return this.monitoringAdminService.getDeviceDetails(deviceId)
  }

  @Post('devices/:deviceId/unpair')
  async unpairDevice(@Param('deviceId') deviceId: string) {
    return this.monitoringAdminService.unpairDevice(deviceId)
  }

  // App Limits
  @Get('app-limits')
  async listAppLimits(@Query('limit') limit: number = 50) {
    return this.monitoringAdminService.listAppLimits(limit)
  }

  @Put('app-limits/:limitId')
  async updateAppLimit(@Param('limitId') limitId: string, @Body() limitData: any) {
    return this.monitoringAdminService.updateAppLimit(limitId, limitData)
  }

  @Delete('app-limits/:limitId')
  async deleteAppLimit(@Param('limitId') limitId: string) {
    return this.monitoringAdminService.deleteAppLimit(limitId)
  }

  // Routines
  @Get('routines')
  async listRoutines(@Query('limit') limit: number = 50) {
    return this.monitoringAdminService.listRoutines(limit)
  }

  @Get('routines/:routineId')
  async getRoutine(@Param('routineId') routineId: string) {
    return this.monitoringAdminService.getRoutine(routineId)
  }

  @Put('routines/:routineId')
  async updateRoutine(@Param('routineId') routineId: string, @Body() routineData: any) {
    return this.monitoringAdminService.updateRoutine(routineId, routineData)
  }

  @Delete('routines/:routineId')
  async deleteRoutine(@Param('routineId') routineId: string) {
    return this.monitoringAdminService.deleteRoutine(routineId)
  }

  // Command Queue
  @Get('command-queue')
  async listCommandQueue(@Query('limit') limit: number = 50) {
    return this.monitoringAdminService.listCommandQueue(limit)
  }

  @Post('command-queue/:commandId/execute')
  async executeCommand(@Param('commandId') commandId: string) {
    return this.monitoringAdminService.executeCommand(commandId)
  }

  @Post('command-queue/:commandId/cancel')
  async cancelCommand(@Param('commandId') commandId: string) {
    return this.monitoringAdminService.cancelCommand(commandId)
  }

  // Activity Logs
  @Get('activity-logs')
  async listActivityLogs(@Query('limit') limit: number = 100) {
    return this.monitoringAdminService.listActivityLogs(limit)
  }

  @Get('activity-logs/export')
  async exportActivityLogs(@Query('format') format: string = 'csv') {
    return this.monitoringAdminService.exportActivityLogs(format)
  }
}
