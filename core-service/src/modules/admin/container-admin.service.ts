import { Injectable } from '@nestjs/common'
import { exec } from 'child_process'
import { promisify } from 'util'

const execAsync = promisify(exec)

@Injectable()
export class ContainerAdminService {
  async listContainers() {
    try {
      const { stdout } = await execAsync('docker ps --format "{{.ID}}|{{.Names}}|{{.Image}}|{{.Status}}|{{.Ports}}"')
      const lines = stdout.trim().split('\n')
      
      const containers = lines.map(line => {
        const [id, name, image, status, ports] = line.split('|')
        const isRunning = status.includes('Up')
        const uptime = isRunning ? status.match(/Up (.+)/)?.[1] || 'unknown' : 'stopped'
        
        return {
          id,
          name,
          image,
          status: isRunning ? 'running' : 'stopped',
          health: isRunning ? 'healthy' : 'unhealthy',
          cpuUsage: 0,
          memoryUsage: 0,
          uptime,
          ports: this.parsePorts(ports),
        }
      })
      
      return containers
    } catch (error) {
      console.error('Failed to list containers:', error)
      return []
    }
  }

  async getSystemHealth() {
    try {
      const containers = await this.listContainers()
      const runningCount = containers.filter((c) => c.status === 'running').length
      
      return {
        runningContainers: runningCount,
        totalContainers: containers.length,
        systemHealth: runningCount > 0 ? 100 : 0,
        uptime: 'unknown',
        totalCpuUsage: 0,
        totalMemoryUsage: 0,
      }
    } catch (error) {
      console.error('Failed to get system health:', error)
      return {
        runningContainers: 0,
        totalContainers: 0,
        systemHealth: 0,
        uptime: 'unknown',
        totalCpuUsage: 0,
        totalMemoryUsage: 0,
      }
    }
  }

  async getContainerHealth(containerName: string) {
    try {
      const containers = await this.listContainers()
      const container = containers.find((c) => c.name === containerName)
      
      if (!container) {
        throw new Error(`Container ${containerName} not found`)
      }
      
      let startedAt = 'unknown'
      try {
        const { stdout } = await execAsync(`docker inspect ${containerName} --format '{{.State.StartedAt}}'`)
        startedAt = stdout.trim()
      } catch (e) {
        startedAt = 'unknown'
      }
      
      return {
        ...container,
        startedAt,
      }
    } catch (error) {
      console.error('Failed to get container health:', error)
      throw error
    }
  }

  async restartContainer(containerName: string) {
    try {
      await execAsync(`docker restart ${containerName}`)
      return { success: true, message: `Container ${containerName} restart initiated` }
    } catch (error) {
      console.error('Failed to restart container:', error)
      throw error
    }
  }

  async stopContainer(containerName: string) {
    try {
      await execAsync(`docker stop ${containerName}`)
      return { success: true, message: `Container ${containerName} stop initiated` }
    } catch (error) {
      console.error('Failed to stop container:', error)
      throw error
    }
  }

  async startContainer(containerName: string) {
    try {
      await execAsync(`docker start ${containerName}`)
      return { success: true, message: `Container ${containerName} start initiated` }
    } catch (error) {
      console.error('Failed to start container:', error)
      throw error
    }
  }

  async getContainerLogs(containerName: string, tail: number = 50) {
    try {
      const { stdout } = await execAsync(`docker logs --tail ${tail} ${containerName}`)
      return stdout.trim().split('\n')
    } catch (error) {
      console.error('Failed to get container logs:', error)
      return []
    }
  }

  private parsePorts(portsString: string): Array<{ hostPort: number; containerPort: number; protocol: string }> {
    if (!portsString) return []
    
    const ports: Array<{ hostPort: number; containerPort: number; protocol: string }> = []
    const portMappings = portsString.split(',').map(p => p.trim())
    
    for (const mapping of portMappings) {
      const match = mapping.match(/(\d+):(\d+)\/(tcp|udp)/)
      if (match) {
        ports.push({
          hostPort: parseInt(match[1]),
          containerPort: parseInt(match[2]),
          protocol: match[3],
        })
      }
    }
    
    return ports
  }
}
