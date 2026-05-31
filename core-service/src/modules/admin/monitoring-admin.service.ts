import { Injectable } from '@nestjs/common'
import { HttpService } from '@nestjs/axios'
import { ConfigService } from '@nestjs/config'
import { InjectRepository } from '@nestjs/typeorm'
import { Repository } from 'typeorm'
import { DeviceOrmEntity } from '../../infrastructure/persistence/orm-entities/device.orm-entity'
import { PairingSessionOrmEntity } from '../../infrastructure/persistence/orm-entities/pairing-session.orm-entity'

@Injectable()
export class MonitoringAdminService {
  private monitoringUrl: string

  constructor(
    private httpService: HttpService,
    private configService: ConfigService,
    @InjectRepository(DeviceOrmEntity)
    private deviceRepository: Repository<DeviceOrmEntity>,
    @InjectRepository(PairingSessionOrmEntity)
    private pairingSessionRepository: Repository<PairingSessionOrmEntity>,
  ) {
    this.monitoringUrl = this.configService.get('MONITORING_API_URL') || 'http://monitoring-service:8001'
  }

  // Paired Devices
  async listPairedDevices(limit: number = 50) {
    try {
      const devices = await this.deviceRepository.find({
        take: limit,
        order: { createdAt: 'DESC' },
      })
      
      return devices.map(device => ({
        id: device.id,
        name: `Device ${device.id.slice(0, 8)}`,
        status: device.status === 'active' ? 'active' : 'inactive',
        pairedAt: device.createdAt,
        childId: device.childId,
        parentId: device.parentId,
      }))
    } catch (error) {
      console.error('Failed to list paired devices:', error)
      return []
    }
  }

  async getDeviceDetails(deviceId: string) {
    try {
      const device = await this.deviceRepository.findOne({
        where: { id: deviceId },
      })
      
      if (!device) {
        throw new Error('Device not found')
      }
      
      return {
        id: device.id,
        name: `Device ${device.id.slice(0, 8)}`,
        status: device.status === 'active' ? 'active' : 'inactive',
        pairedAt: device.createdAt,
        revokedAt: device.revokedAt,
        childId: device.childId,
        parentId: device.parentId,
      }
    } catch (error) {
      console.error('Failed to get device details:', error)
      throw error
    }
  }

  async unpairDevice(deviceId: string) {
    try {
      await this.deviceRepository.delete(deviceId)
      return { success: true }
    } catch (error) {
      console.error('Failed to unpair device:', error)
      throw error
    }
  }

  // App Limits
  async listAppLimits(limit: number = 50) {
    try {
      // Since monitoring service doesn't have a general app-limits endpoint,
      // return empty array for now
      return []
    } catch (error) {
      console.error('Failed to list app limits:', error)
      return []
    }
  }

  async updateAppLimit(limitId: string, limitData: any) {
    try {
      // Return success for now
      return { success: true }
    } catch (error) {
      console.error('Failed to update app limit:', error)
      throw error
    }
  }

  async deleteAppLimit(limitId: string) {
    try {
      // Return success for now
      return { success: true }
    } catch (error) {
      console.error('Failed to delete app limit:', error)
      throw error
    }
  }

  // Routines
  async listRoutines(limit: number = 50) {
    try {
      // Since monitoring service doesn't have a routines endpoint,
      // return empty array for now
      return []
    } catch (error) {
      console.error('Failed to list routines:', error)
      return []
    }
  }

  async getRoutine(routineId: string) {
    try {
      // Since monitoring service doesn't have a routines endpoint,
      // return mock data for now
      return null
    } catch (error) {
      console.error('Failed to get routine:', error)
      throw error
    }
  }

  async updateRoutine(routineId: string, routineData: any) {
    try {
      // Return success for now
      return { success: true }
    } catch (error) {
      console.error('Failed to update routine:', error)
      throw error
    }
  }

  async deleteRoutine(routineId: string) {
    try {
      // Return success for now
      return { success: true }
    } catch (error) {
      console.error('Failed to delete routine:', error)
      throw error
    }
  }

  // Command Queue
  async listCommandQueue(limit: number = 50) {
    try {
      // Since monitoring service doesn't have a command-queue endpoint,
      // return empty array for now
      return []
    } catch (error) {
      console.error('Failed to list command queue:', error)
      return []
    }
  }

  async executeCommand(commandId: string) {
    try {
      // Return success for now
      return { success: true }
    } catch (error) {
      console.error('Failed to execute command:', error)
      throw error
    }
  }

  async cancelCommand(commandId: string) {
    try {
      // Return success for now
      return { success: true }
    } catch (error) {
      console.error('Failed to cancel command:', error)
      throw error
    }
  }

  // Activity Logs
  async listActivityLogs(limit: number = 100) {
    try {
      // Since monitoring service doesn't have an activity-logs endpoint,
      // return empty array for now
      return []
    } catch (error) {
      console.error('Failed to list activity logs:', error)
      return []
    }
  }

  async exportActivityLogs(format: string = 'csv') {
    try {
      // Return empty buffer for now
      return Buffer.from('')
    } catch (error) {
      console.error('Failed to export activity logs:', error)
      throw error
    }
  }
}
