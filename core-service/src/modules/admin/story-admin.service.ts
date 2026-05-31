import { Injectable } from '@nestjs/common'
import { HttpService } from '@nestjs/axios'
import { ConfigService } from '@nestjs/config'
import { InjectRepository } from '@nestjs/typeorm'
import { Repository } from 'typeorm'

@Injectable()
export class StoryAdminService {
  private storytellerUrl: string

  constructor(
    private httpService: HttpService,
    private configService: ConfigService,
  ) {
    this.storytellerUrl = this.configService.get('STORYTELLER_API_URL') || 'http://storyteller-ai:3001'
  }

  async listStories(limit: number = 50, offset: number = 0) {
    try {
      // Since storyteller-ai doesn't have a general /stories endpoint,
      // return empty array for now. The stories are child-specific.
      return []
    } catch (error) {
      console.error('Failed to list stories:', error)
      return []
    }
  }

  async listFlaggedStories(limit: number = 50) {
    try {
      // Since storyteller-ai doesn't have a flagged stories endpoint,
      // return empty array for now.
      return []
    } catch (error) {
      console.error('Failed to list flagged stories:', error)
      return []
    }
  }

  async getMetrics() {
    try {
      // Return mock metrics for now since the storyteller-ai API doesn't have a metrics endpoint
      return {
        totalStories: 0,
        activeStories: 0,
        flaggedStories: 0,
        approvedStories: 0,
        rejectedStories: 0,
      }
    } catch (error) {
      console.error('Failed to get metrics:', error)
      return {
        totalStories: 0,
        activeStories: 0,
        flaggedStories: 0,
        approvedStories: 0,
        rejectedStories: 0,
      }
    }
  }

  async getStory(storyId: string) {
    try {
      const response = await this.httpService
        .get(`${this.storytellerUrl}/story/${storyId}`, {
          timeout: 5000,
        })
        .toPromise()
      return response!.data
    } catch (error) {
      console.error('Failed to get story:', error)
      throw error
    }
  }

  async updateStory(storyId: string, storyData: any) {
    try {
      await this.httpService
        .put(`${this.storytellerUrl}/story/${storyId}`, storyData, {
          timeout: 5000,
        })
        .toPromise()
      return { success: true }
    } catch (error) {
      console.error('Failed to update story:', error)
      throw error
    }
  }

  async deleteStory(storyId: string) {
    try {
      await this.httpService
        .delete(`${this.storytellerUrl}/story/${storyId}`, {
          timeout: 5000,
        })
        .toPromise()
      return { success: true }
    } catch (error) {
      console.error('Failed to delete story:', error)
      throw error
    }
  }

  async flagStory(storyId: string, reason: string) {
    try {
      await this.httpService
        .post(`${this.storytellerUrl}/story/${storyId}/flag`, { reason }, {
          timeout: 5000,
        })
        .toPromise()
      return { success: true }
    } catch (error) {
      console.error('Failed to flag story:', error)
      throw error
    }
  }

  async approveFlaggedStory(storyId: string) {
    try {
      await this.httpService
        .post(`${this.storytellerUrl}/story/${storyId}/approve-flag`, {}, {
          timeout: 5000,
        })
        .toPromise()
      return { success: true }
    } catch (error) {
      console.error('Failed to approve flagged story:', error)
      throw error
    }
  }

  async rejectFlaggedStory(storyId: string, reason: string) {
    try {
      await this.httpService
        .post(`${this.storytellerUrl}/story/${storyId}/reject-flag`, { reason }, {
          timeout: 5000,
        })
        .toPromise()
      return { success: true }
    } catch (error) {
      console.error('Failed to reject flagged story:', error)
      throw error
    }
  }
}
