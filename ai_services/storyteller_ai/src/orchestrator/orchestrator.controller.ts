import { Controller, Post, Get, Body, Param, Query, ParseIntPipe, Logger } from '@nestjs/common';
import { OrchestratorService } from './orchestrator.service';

/**
 * Session lifecycle API
 *
 * POST   /sessions                               — parent creates session (returns immediately, generation in background)
 * GET    /sessions/by-child/:childId             — list a child's sessions (library); ?status=completed by default
 * GET    /sessions/:id                           — poll status (generating | ready | in_progress | completed | error)
 * GET    /sessions/:id/beats/:beatNumber         — get one beat (narrative + image + choice state)
 * POST   /sessions/:id/beats/:beatNumber/choice  — child submits a choice (requires choice_index + choice)
 * GET    /sessions/:id/world-state              — parent dashboard: plot summary, moral lessons, child choices
 */
@Controller('sessions')
export class OrchestratorController {
  private readonly logger = new Logger(OrchestratorController.name);

  constructor(private readonly orchestratorService: OrchestratorService) {}

  @Post()
  async createSession(@Body() body: any) {
    const session = await this.orchestratorService.startSession({
      config_id: body.config_id,
      child_id: body.child_id,
      // New variety fields
      story_world: body.story_world ?? body.theme ?? '',
      narrative_tone: body.narrative_tone ?? body.theme ?? '',
      selected_characters: body.selected_characters ?? body.selected_species ?? [],
      story_mood: body.story_mood ?? 'Adventurous & Exciting',
      // Legacy fields (kept for backward compat with old clients)
      theme: body.theme ?? body.narrative_tone ?? '',
      selected_species: body.selected_species ?? body.selected_characters ?? [],
      character_count: body.character_count,
      value_focus: body.value_focus,
      age_group: body.age_group,
    });

    return {
      session_id: session.id,
      status: session.status,
      message: 'Story generation started. Poll GET /sessions/:id until status is "ready".',
    };
  }

  @Get('latest-by-child/:childId')
  async getLatestByChild(@Param('childId') childId: string) {
    const session = await this.orchestratorService.getLatestSessionByChild(childId);
    if (!session) return { session: null };
    return {
      session: {
        session_id: session.id,
        status: session.status,
        current_beat: session.current_beat,
        created_at: session.created_at,
        completed_at: session.completed_at ?? null,
      },
    };
  }

  @Get('all')
  async listAll(
    @Query('status') status?: string,
    @Query('limit') limit?: string,
    @Query('offset') offset?: string,
  ) {
    return this.orchestratorService.listAllSessions(
      status,
      limit ? Number(limit) : 50,
      offset ? Number(offset) : 0,
    );
  }

  @Get('by-child/:childId')
  async listByChild(
    @Param('childId') childId: string,
    @Query('status') status?: string,
  ) {
    return this.orchestratorService.listSessionsByChild(childId, status ?? 'completed');
  }

  @Get(':id')
  async getSession(@Param('id') id: string) {
    const session = await this.orchestratorService.getSession(id);
    const treeKeys = Object.keys(session.beats_tree);
    return {
      session_id: session.id,
      status: session.status,
      current_beat: session.current_beat,
      age_group: session.age_group,
      choice_path: session.choice_path,
      generated_beats: treeKeys.length,
      title: session.blueprint?.title ?? null,
      completed_at: session.completed_at ?? null,
      created_at: session.created_at,
    };
  }

  @Get(':id/beats/:beatNumber')
  async getBeat(
    @Param('id') id: string,
    @Param('beatNumber', ParseIntPipe) beatNumber: number,
  ) {
    return this.orchestratorService.getBeat(id, beatNumber);
  }

  @Post(':id/beats/:beatNumber/choice')
  async submitChoice(
    @Param('id') id: string,
    @Param('beatNumber', ParseIntPipe) beatNumber: number,
    @Body() body: { choice_index?: number; choice: string },
  ) {
    // choice_index must be 0 or 1. Default to 0 as a safe fallback so older
    // clients that only send choice text don't crash the branch router.
    const choiceIndex = body.choice_index === 0 || body.choice_index === 1
      ? body.choice_index
      : 0;

    const result = await this.orchestratorService.submitChoice(
      id,
      beatNumber,
      choiceIndex,
      body.choice,
    );

    return {
      recorded: true,
      completed: result.completed,
      next_beat_number: result.completed ? null : beatNumber + 1,
      next_beat_ready: result.next_beat_ready,
      next_beat: result.next_beat,
    };
  }

  @Get(':id/world-state')
  async getWorldState(@Param('id') id: string) {
    return this.orchestratorService.getWorldState(id);
  }

  @Post('free-drawing')
  async submitFreeDrawing(@Body() body: { sketch_b64: string; style?: string }) {
    return this.orchestratorService.submitFreeDrawing(body.sketch_b64, body.style ?? 'cartoon');
  }

  @Post(':id/drawing')
  async submitDrawing(
    @Param('id') id: string,
    @Body() body: { sketch_b64: string; style?: string },
  ) {
    return this.orchestratorService.submitDrawing(id, body.sketch_b64, body.style ?? 'cartoon');
  }
}
