import { Controller, Get, Post, Param, Query, Body } from '@nestjs/common';
import { SportService } from './sport.service';

@Controller('sport')
export class SportController {
  constructor(private readonly sportService: SportService) {}

  @Get('profile/:childId')
  getProfile(@Param('childId') childId: string) {
    return this.sportService.getProfile(childId);
  }

  @Get('daily/:childId')
  getDailyExercise(
    @Param('childId') childId: string,
    @Query('session_id') sessionId?: string,
  ) {
    return this.sportService.getDailyExercise(childId, sessionId);
  }

  @Post('sessions')
  completeSession(
    @Body() body: {
      child_id: string;
      exercise_id: string;
      actual_reps: number;
      target_reps: number;
      story_session_id?: string;
    },
  ) {
    return this.sportService.completeSession(body);
  }

  @Get('history/:childId')
  getHistory(
    @Param('childId') childId: string,
    @Query('limit') limit?: string,
  ) {
    return this.sportService.getHistory(childId, limit ? parseInt(limit) : 30);
  }
}
