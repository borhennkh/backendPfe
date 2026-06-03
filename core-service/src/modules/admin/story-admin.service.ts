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
    const take = Number(limit) || 50
    const skip = Number(offset) || 0
    try {
      // Two story sources live in storyteller-ai: completed/in-progress
      // "adventures" (story_sessions) and legacy "classic" stories
      // (generated_stories). Pull both and merge into one moderation list.
      const [adventuresRes, classicRes] = await Promise.all([
        this.httpService
          .get(`${this.storytellerUrl}/sessions/all`, {
            params: { limit: take, offset: skip },
            timeout: 5000,
          })
          .toPromise()
          .catch(() => null),
        this.httpService
          .get(`${this.storytellerUrl}/story/all`, {
            params: { limit: take, offset: skip },
            timeout: 5000,
          })
          .toPromise()
          .catch(() => null),
      ])

      const adventures = ((adventuresRes?.data as any[]) ?? []).map((s) => ({
        id: s.id,
        title: s.title || 'Untitled Adventure',
        description: `Interactive adventure · part ${s.current_beat}/5 · ${s.status}`,
        author: s.child_id,
        createdAt: s.created_at,
        content: '',
        type: 'adventure',
        status: s.status,
      }))

      const classic = ((classicRes?.data as any[]) ?? []).map((s) => ({
        id: s.id,
        title: s.story_title || 'Untitled Story',
        description: 'Generated story',
        author: s.child_id,
        createdAt: s.created_at,
        content: ((s.story_content?.sections as any[]) ?? [])
          .map((sec) => sec.narrative)
          .join('\n\n'),
        type: 'classic',
        status: 'active',
      }))

      return [...adventures, ...classic]
        .sort(
          (a, b) =>
            new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime(),
        )
        .slice(0, take)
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
    // Keys match what the dashboard reads: totalStories, flaggedCount,
    // approvedCount, rejectedCount. Moderation isn't implemented yet, so the
    // flag/approve/reject counts are 0 until that system exists.
    try {
      const stories = await this.listStories(1000, 0)
      return {
        totalStories: stories.length,
        flaggedCount: 0,
        approvedCount: 0,
        rejectedCount: 0,
      }
    } catch (error) {
      console.error('Failed to get metrics:', error)
      return {
        totalStories: 0,
        flaggedCount: 0,
        approvedCount: 0,
        rejectedCount: 0,
      }
    }
  }

  async getStory(storyId: string) {
    // The id may be a classic story or an adventure session. Try the classic
    // endpoint first (returns null for a non-match), then fall back to sessions.
    try {
      const response = await this.httpService
        .get(`${this.storytellerUrl}/story/${storyId}`, { timeout: 5000 })
        .toPromise()
      if (response?.data) return response.data
    } catch (error) {
      // ignore — fall through to the session lookup
    }

    try {
      const response = await this.httpService
        .get(`${this.storytellerUrl}/sessions/${storyId}`, { timeout: 5000 })
        .toPromise()
      return response?.data ?? null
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
