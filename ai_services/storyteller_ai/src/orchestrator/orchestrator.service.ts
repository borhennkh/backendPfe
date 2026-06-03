import { Injectable, Logger, NotFoundException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { StorySession, BeatData, StoredBlueprint } from '../session/entities/story-session.entity';
import { WorldState } from '../world-state/entities/world-state.entity';
import { BeatPlan } from '../agents/story-architect.service';
import { MemoryKeeperService } from '../agents/memory-keeper.service';
import { LangGraphClientService } from './langgraph-client.service';

export interface CreateSessionInput {
  config_id: string;
  child_id: string;
  // New variety fields
  story_world: string;
  narrative_tone: string;
  selected_characters: string[];
  story_mood: string;
  // Legacy fields kept for backward compat
  theme: string;
  selected_species: string[];
  character_count: number;
  value_focus: string;
  age_group: string;
}

interface BranchContext {
  plot_so_far: string;
  child_choices: string[];
  moral_lessons: string[];
}

// Text-only beat result before the image is attached
interface TextBeatResult {
  key: string;
  choiceText: string;
  beat: BeatData & { plot_so_far_after: string; moral_lessons_after: string[] };
}

@Injectable()
export class OrchestratorService {
  private readonly logger = new Logger(OrchestratorService.name);

  constructor(
    @InjectRepository(StorySession)
    private sessionRepo: Repository<StorySession>,
    @InjectRepository(WorldState)
    private worldStateRepo: Repository<WorldState>,
    private langGraph: LangGraphClientService,
    private memoryKeeper: MemoryKeeperService,
  ) {}

  private beatKey(beatNumber: number, priorChoicePath: string): string {
    return beatNumber === 1 ? 'root' : `${beatNumber}-${priorChoicePath}`;
  }

  // ── Session creation ──────────────────────────────────────────────────────────

  async startSession(input: CreateSessionInput): Promise<StorySession> {
    this.logger.log(`Starting session for child ${input.child_id}, world: ${input.story_world ?? input.theme}, tone: ${input.narrative_tone ?? ''}`);

    const session = await this.sessionRepo.save(
      this.sessionRepo.create({
        config_id: input.config_id,
        child_id: input.child_id,
        age_group: input.age_group,
        value_focus: input.value_focus,
        status: 'generating',
        current_beat: 1,
        beats_tree: {},
        choice_path: '',
        blueprint: null,
      }),
    );

    const worldState = await this.worldStateRepo.save(
      this.worldStateRepo.create({
        session_id: session.id,
        theme: input.story_world
        ? `${input.story_world} — ${input.narrative_tone}`
        : input.theme,
        characters: [],
        setting: '',
        plot_so_far: '',
        child_choices: [],
        moral_lessons: [],
      }),
    );

    this.runGeneration(session, worldState, input).catch(err =>
      this.logger.error(`Background generation failed for ${session.id}: ${err.message}`),
    );

    return session;
  }

  private async runGeneration(
    session: StorySession,
    worldState: WorldState,
    input: CreateSessionInput,
  ): Promise<void> {
    try {
      // ── Step 1: Blueprint ────────────────────────────────────────────────────
      this.logger.log(`[${session.id}] Running StoryArchitect...`);

      const SOCIAL_VALUES = ['friendship', 'sharing', 'teamwork', 'cooperation', 'kindness', 'empathy', 'respect', 'trust', 'loyalty', 'generosity'];
      const needsInteraction = SOCIAL_VALUES.some(v => input.value_focus.toLowerCase().includes(v));
      const effectiveCharacterCount = needsInteraction ? Math.max(input.character_count, 2) : input.character_count;

      const blueprint = await this.langGraph.generateBlueprint({
        // New richer fields
        story_world: input.story_world,
        narrative_tone: input.narrative_tone,
        selected_characters: input.selected_characters,
        story_mood: input.story_mood,
        // Legacy fields for Python backward compat
        theme: input.story_world
          ? `${input.story_world} — ${input.narrative_tone}`
          : input.theme,
        selected_species: input.selected_characters?.length
          ? input.selected_characters
          : input.selected_species,
        character_count: effectiveCharacterCount,
        value_focus: input.value_focus,
        age_group: input.age_group,
      });

      worldState.characters = blueprint.characters as any;
      worldState.setting    = blueprint.setting;
      await this.worldStateRepo.save(worldState);

      const storedBlueprint: StoredBlueprint = {
        title:      blueprint.title,
        beat_plans: blueprint.beat_plans,
        characters: blueprint.characters,
        setting:    blueprint.setting,
      };
      session.blueprint = storedBlueprint;
      await this.sessionRepo.save(session);

      // ── Step 2: Generate all texts first (sequential, fast ~45s) ─────────────
      // Beat 1 text
      this.logger.log(`[${session.id}] Generating beat 1 text...`);
      const beat1Text = await this.generateBeatText(
        blueprint.beat_plans[0],
        worldState,
        { plot_so_far: '', child_choices: [], moral_lessons: [] },
        input.value_focus,
        input.age_group,
      );

      // Beat 2 variant texts — each assumes a different hypothetical choice at Beat 1
      this.logger.log(`[${session.id}] Generating beat 2 variant texts...`);
      const beat2Texts: TextBeatResult[] = [];
      for (const choiceIndex of [0, 1]) {
        const choiceText = beat1Text.choice_options[choiceIndex] ?? `Option ${choiceIndex + 1}`;
        const ctx: BranchContext = {
          plot_so_far:   beat1Text.plot_so_far_after ?? '',
          child_choices: [`Beat 1: ${choiceText}`],
          moral_lessons: beat1Text.moral_lessons_after?.length
            ? beat1Text.moral_lessons_after
            : [],
        };
        const textBeat = await this.generateBeatText(
          blueprint.beat_plans[1], worldState, ctx, input.value_focus, input.age_group,
        );
        beat2Texts.push({ key: this.beatKey(2, String(choiceIndex)), choiceText, beat: textBeat });
      }

      // ── Step 3: Fire all 3 images in parallel ─────────────────────────────────
      // HF API decides the actual concurrency on its end.
      // With a paid/multi-worker Space this cuts startup from ~9 min to ~3 min.
      this.logger.log(`[${session.id}] Generating all 3 scene images in parallel...`);

      const allForImages = [
        { beat: beat1Text, plan: blueprint.beat_plans[0] },
        ...beat2Texts.map(t => ({ beat: t.beat, plan: blueprint.beat_plans[1] })),
      ];

      const imageResults = await Promise.allSettled(
        allForImages.map(({ beat, plan }) =>
          this.langGraph.generateBeatImage({
            characters:     worldState.characters as any[],
            setting:        worldState.setting,
            narrative_text: beat.narrative_text,
            beat_type:      plan.beat_type,
            emotional_tone: plan.emotional_tone,
          }),
        ),
      );

      // ── Step 4: Assemble complete beats and save in a single write ────────────
      const beatsTree: Record<string, BeatData> = {};

      const toImg = (r: PromiseSettledResult<any>) =>
        r.status === 'fulfilled'
          ? r.value
          : { scene_image_b64: '', image_prompt: '', image_status: 'failed' };

      beatsTree['root'] = this.assembleBeat(beat1Text, toImg(imageResults[0]), []);

      beat2Texts.forEach(({ key, choiceText, beat }, i) => {
        beatsTree[key] = this.assembleBeat(
          beat,
          toImg(imageResults[i + 1]),
          [`Beat 1: ${choiceText}`],
        );
      });

      const ready = await this.sessionRepo.findOne({ where: { id: session.id } });
      if (ready) {
        ready.beats_tree = beatsTree;
        ready.status     = 'ready';
        await this.sessionRepo.save(ready);
      }
      this.logger.log(`[${session.id}] Session ready — Beat 1 + both Beat 2 variants complete.`);

    } catch (error) {
      this.logger.error(`[${session.id}] Generation failed: ${error.message}`);
      const s = await this.sessionRepo.findOne({ where: { id: session.id } });
      if (s) { s.status = 'error'; await this.sessionRepo.save(s); }
    }
  }

  // ── Child submits a choice ────────────────────────────────────────────────────

  async submitChoice(
    sessionId: string,
    beatNumber: number,
    choiceIndex: number,
    choiceText: string,
  ): Promise<{ completed: boolean; next_beat: BeatData | null; next_beat_ready: boolean }> {
    const session = await this.sessionRepo.findOne({ where: { id: sessionId } });
    if (!session) throw new NotFoundException(`Session ${sessionId} not found`);

    const worldState = await this.worldStateRepo.findOne({ where: { session_id: sessionId } });
    if (!worldState) throw new NotFoundException(`WorldState for ${sessionId} not found`);

    const currentKey  = this.beatKey(beatNumber, session.choice_path);
    const currentBeat = session.beats_tree[currentKey];
    if (!currentBeat) throw new NotFoundException(`Beat "${currentKey}" not found — still generating?`);

    session.beats_tree = {
      ...session.beats_tree,
      [currentKey]: {
        ...currentBeat,
        choice_made:       choiceText,
        choice_index_made: choiceIndex,
        choice_timestamp:  new Date().toISOString(),
      },
    };

    const newChoicePath  = session.choice_path + choiceIndex.toString();
    session.choice_path  = newChoicePath;
    const completed      = beatNumber >= 5;
    session.current_beat = completed ? 5 : beatNumber + 1;
    session.status       = completed ? 'completed' : 'in_progress';
    if (completed) session.completed_at = new Date() as any;
    await this.sessionRepo.save(session);

    setTimeout(() => {
      this.updateWorldStateAsync(worldState, beatNumber, currentBeat, choiceText, session.value_focus)
        .catch(err => this.logger.error(`[${sessionId}] WorldState update failed: ${err.message}`));
    }, 5_000);

    if (completed) return { completed: true, next_beat: null, next_beat_ready: false };

    const freshSession   = await this.sessionRepo.findOne({ where: { id: sessionId } });
    const nextBeatNumber = beatNumber + 1;
    const nextKey        = this.beatKey(nextBeatNumber, newChoicePath);
    const nextBeat       = freshSession?.beats_tree[nextKey] ?? null;

    // Pre-generate 2 beats ahead in background.
    // Beats are only written to DB when fully complete (text + image), so
    // the kid never sees a partial beat.
    const nextNextBeatNumber = beatNumber + 2;
    if (nextNextBeatNumber <= 5 && freshSession?.blueprint) {
      if (nextBeat) {
        this.generateNextLevelPair(sessionId, newChoicePath, nextBeat, nextBeatNumber)
          .catch(err => this.logger.error(`[${sessionId}] Next-level generation failed: ${err.message}`));
      } else {
        // Next beat still generating — wait for it to land, then trigger the level after
        this.waitAndGenerateNextLevel(sessionId, newChoicePath, nextBeatNumber, nextKey)
          .catch(err => this.logger.error(`[${sessionId}] Wait-and-generate failed: ${err.message}`));
      }
    }

    return {
      completed:       false,
      next_beat:       nextBeat,
      next_beat_ready: !!nextBeat,
    };
  }

  // Poll until the parent beat is fully in the DB, then generate the next level.
  private async waitAndGenerateNextLevel(
    sessionId: string,
    parentChoicePath: string,
    parentBeatNumber: number,
    parentKey: string,
  ): Promise<void> {
    const maxWaitMs      = 10 * 60 * 1000;
    const pollIntervalMs = 5_000;
    const deadline       = Date.now() + maxWaitMs;

    this.logger.log(`[${sessionId}] Waiting for complete beat ${parentKey}...`);

    while (Date.now() < deadline) {
      const s          = await this.sessionRepo.findOne({ where: { id: sessionId } });
      const parentBeat = s?.beats_tree[parentKey];
      if (parentBeat) {
        this.logger.log(`[${sessionId}] ${parentKey} landed — generating next level.`);
        await this.generateNextLevelPair(sessionId, parentChoicePath, parentBeat, parentBeatNumber);
        return;
      }
      await new Promise(r => setTimeout(r, pollIntervalMs));
    }
    this.logger.error(`[${sessionId}] Timed out waiting for ${parentKey}.`);
  }

  private async updateWorldStateAsync(
    worldState: WorldState,
    beatNumber: number,
    currentBeat: BeatData,
    choiceText: string,
    valueFocus: string,
  ): Promise<void> {
    const wsUpdate = await this.memoryKeeper.updateState({
      beat_number:           beatNumber,
      beat_type:             currentBeat.beat_type,
      narrative_text:        currentBeat.narrative_text,
      choice_made:           choiceText,
      current_plot_so_far:   worldState.plot_so_far,
      current_moral_lessons: worldState.moral_lessons,
      current_child_choices: worldState.child_choices,
      characters:            worldState.characters,
      value_focus:           valueFocus,
    });
    const fresh = await this.worldStateRepo.findOne({ where: { id: worldState.id } });
    if (fresh) {
      fresh.child_choices = wsUpdate.child_choices;
      fresh.moral_lessons = wsUpdate.moral_lessons;
      fresh.plot_so_far   = wsUpdate.plot_so_far;
      await this.worldStateRepo.save(fresh);
    }
  }

  // ── Generate the next level pair ──────────────────────────────────────────────

  private async generateNextLevelPair(
    sessionId: string,
    parentChoicePath: string,
    parentBeat: BeatData,
    parentBeatNumber: number,
  ): Promise<void> {
    const session = await this.sessionRepo.findOne({ where: { id: sessionId } });
    if (!session?.blueprint) return;

    const nextBeatNumber = parentBeatNumber + 1;
    if (nextBeatNumber > 5) return;

    const worldState = await this.worldStateRepo.findOne({ where: { session_id: sessionId } });
    if (!worldState) return;

    await this.generateBranchPair(
      sessionId,
      parentChoicePath,
      parentBeat,
      session.blueprint.beat_plans[nextBeatNumber - 1],
      worldState,
      session.value_focus,
      session.age_group,
    );
  }

  // ── Core: both variants — texts sequential, then images in parallel ───────────
  // Beats are NEVER written to DB until both text and image are complete.
  // The kid either sees a complete beat or waits — never a broken partial state.

  private async generateBranchPair(
    sessionId: string,
    parentChoicePath: string,
    parentBeat: BeatData,
    nextBeatPlan: BeatPlan,
    worldState: WorldState,
    valueFocus: string,
    ageGroup: string,
  ): Promise<void> {
    const nextBeatNumber = nextBeatPlan.beat_number;

    // Phase 1: texts sequential (avoids Groq TPM bursts)
    const textResults: TextBeatResult[] = [];
    for (const choiceIndex of [0, 1]) {
      const choiceText = parentBeat.choice_options[choiceIndex] ?? `Option ${choiceIndex + 1}`;
      const newPath    = parentChoicePath + choiceIndex.toString();
      const newKey     = this.beatKey(nextBeatNumber, newPath);

      this.logger.log(`[${sessionId}] Text for ${newKey}...`);

      const branchContext: BranchContext = {
        plot_so_far:   parentBeat.plot_so_far_after ?? '',
        child_choices: [
          ...(parentBeat.child_choices_after ?? []),
          `Beat ${parentBeat.beat_number}: ${choiceText}`,
        ],
        moral_lessons: parentBeat.moral_lessons_after?.length
          ? parentBeat.moral_lessons_after
          : worldState.moral_lessons,
      };

      const beat = await this.generateBeatText(nextBeatPlan, worldState, branchContext, valueFocus, ageGroup);
      textResults.push({ key: newKey, choiceText, beat });
      this.logger.log(`[${sessionId}] Text done for ${newKey}.`);
    }

    // Phase 2: both images in parallel — let HF API determine actual concurrency
    this.logger.log(`[${sessionId}] Generating Beat ${nextBeatNumber} images in parallel...`);
    const imageResults = await Promise.allSettled(
      textResults.map(({ beat }) =>
        this.langGraph.generateBeatImage({
          characters:     worldState.characters as any[],
          setting:        worldState.setting,
          narrative_text: beat.narrative_text,
          beat_type:      nextBeatPlan.beat_type,
          emotional_tone: nextBeatPlan.emotional_tone,
        }),
      ),
    );

    // Phase 3: single DB write with fully assembled beats
    const fresh = await this.sessionRepo.findOne({ where: { id: sessionId } });
    if (!fresh) return;

    const newTree = { ...fresh.beats_tree };
    textResults.forEach(({ key, choiceText, beat }, i) => {
      const img = imageResults[i].status === 'fulfilled'
        ? imageResults[i].value
        : { scene_image_b64: '', image_prompt: '', image_status: 'failed' };

      newTree[key] = this.assembleBeat(
        beat,
        img,
        [
          ...(parentBeat.child_choices_after ?? []),
          `Beat ${parentBeat.beat_number}: ${choiceText}`,
        ],
      );
      this.logger.log(`[${sessionId}] ${key} complete (image_status=${img.image_status}).`);
    });

    fresh.beats_tree = newTree;
    await this.sessionRepo.save(fresh);
    this.logger.log(`[${sessionId}] Beat ${nextBeatNumber} — both variants saved.`);
  }

  // ── Generate beat text only (~15s via LangGraph text pipeline) ────────────────

  private async generateBeatText(
    beatPlan: BeatPlan,
    worldState: WorldState,
    context: BranchContext,
    valueFocus: string,
    ageGroup: string,
  ): Promise<BeatData & { plot_so_far_after: string; moral_lessons_after: string[] }> {
    const result = await this.langGraph.generateBeat({
      beat_plan: {
        beat_number:    beatPlan.beat_number,
        beat_type:      beatPlan.beat_type,
        emotional_tone: beatPlan.emotional_tone,
        summary:        beatPlan.summary,
      },
      characters:    worldState.characters as any[],
      setting:       worldState.setting,
      plot_so_far:   context.plot_so_far,
      child_choices: context.child_choices,
      moral_lessons: context.moral_lessons,
      value_focus:   valueFocus,
      age_group:     ageGroup,
    });

    return {
      beat_number:          beatPlan.beat_number,
      beat_type:            beatPlan.beat_type,
      narrative_text:       result.narrative_text,
      choice_prompt:        result.choice_prompt,
      choice_options:       result.choice_options ?? [],
      scene_image_b64:      '',           // filled in assembleBeat
      image_status:         'generating', // placeholder until assembleBeat
      image_prompt:         '',
      choice_made:          null,
      choice_index_made:    null,
      choice_timestamp:     null,
      plot_so_far_after:    result.plot_so_far_after,
      moral_lessons_after:  result.moral_lessons_after ?? [],
      child_choices_after:  result.child_choices_after ?? [],
    };
  }

  // ── Combine text result + image result into a complete BeatData ───────────────

  private assembleBeat(
    textBeat: BeatData & { plot_so_far_after: string; moral_lessons_after: string[] },
    img: { scene_image_b64: string; image_prompt: string; image_status: string },
    childChoicesAfter: string[],
  ): BeatData {
    return {
      ...textBeat,
      scene_image_b64:     img.scene_image_b64,
      image_prompt:        img.image_prompt,
      image_status:        img.image_status as BeatData['image_status'],
      moral_lessons_after: textBeat.moral_lessons_after,
      child_choices_after: childChoicesAfter,
    };
  }

  // ── Drawing submission ────────────────────────────────────────────────────────

  async submitDrawing(
    sessionId: string,
    sketchB64: string,
    style: string = 'cartoon',
  ): Promise<{ generated_image_b64: string; image_status: string; drawing_task: string }> {
    const session = await this.sessionRepo.findOne({ where: { id: sessionId } });
    if (!session) throw new NotFoundException(`Session ${sessionId} not found`);

    const worldState = await this.worldStateRepo.findOne({ where: { session_id: sessionId } });
    if (!worldState) throw new NotFoundException(`WorldState for ${sessionId} not found`);

    const chars = worldState.characters as any[];
    const drawingTask =
      chars.length > 0
        ? `Draw ${chars[0].name} the ${chars[0].species}!`
        : 'Draw your favorite story character!';

    this.logger.log(`[${sessionId}] Generating drawing image — style: ${style} task: ${drawingTask}`);

    const result = await this.langGraph.generateDrawingImage({
      sketch_b64:       sketchB64,
      task_description: drawingTask,
      characters:       chars,
      setting:          worldState.setting,
      style,
    });

    return { ...result, drawing_task: drawingTask };
  }

  async submitFreeDrawing(
    sketchB64: string,
    style: string = 'cartoon',
  ): Promise<{ generated_image_b64: string; image_status: string }> {
    this.logger.log(`Generating free-mode drawing image — style: ${style}`);
    return this.langGraph.generateDrawingImage({
      sketch_b64:       sketchB64,
      task_description: '',
      characters:       [],
      setting:          '',
      style,
    });
  }

  // ── Read methods ──────────────────────────────────────────────────────────────

  async getSession(sessionId: string): Promise<StorySession> {
    const session = await this.sessionRepo.findOne({ where: { id: sessionId } });
    if (!session) throw new NotFoundException(`Session ${sessionId} not found`);
    return session;
  }

  async getBeat(sessionId: string, beatNumber: number): Promise<BeatData> {
    const session   = await this.getSession(sessionId);
    const priorPath = session.choice_path.slice(0, beatNumber - 1);
    const key       = this.beatKey(beatNumber, priorPath);
    const beat      = session.beats_tree[key];
    if (!beat) throw new NotFoundException(`Beat "${key}" not found — may still be generating`);
    return beat;
  }

  async getWorldState(sessionId: string): Promise<WorldState> {
    const ws = await this.worldStateRepo.findOne({ where: { session_id: sessionId } });
    if (!ws) throw new NotFoundException(`WorldState for ${sessionId} not found`);
    return ws;
  }

  async getLatestSessionByChild(childId: string): Promise<StorySession | null> {
    return this.sessionRepo.findOne({
      where: { child_id: childId },
      order: { created_at: 'DESC' },
    });
  }

  /// List a child's sessions as lightweight library entries. Selects metadata
  /// only — never `beats_tree` (which carries base64 images for every branch)
  /// so the list stays cheap to fetch. `status` defaults to 'completed'.
  async listSessionsByChild(
    childId: string,
    status: string = 'completed',
  ): Promise<Array<{
    id: string;
    title: string | null;
    status: string;
    current_beat: number;
    created_at: Date;
    completed_at: Date | null;
  }>> {
    const sessions = await this.sessionRepo.find({
      where: { child_id: childId, status },
      select: [
        'id',
        'status',
        'current_beat',
        'blueprint',
        'created_at',
        'completed_at',
      ],
      order: { created_at: 'DESC' },
    });

    return sessions.map(s => ({
      id: s.id,
      title: s.blueprint?.title ?? null,
      status: s.status,
      current_beat: s.current_beat,
      created_at: s.created_at,
      completed_at: s.completed_at ?? null,
    }));
  }

  /// Admin: list all sessions across every child (metadata only). Optional
  /// `status` filter; never selects `beats_tree`.
  async listAllSessions(
    status?: string,
    limit: number = 50,
    offset: number = 0,
  ): Promise<Array<{
    id: string;
    child_id: string;
    title: string | null;
    status: string;
    current_beat: number;
    created_at: Date;
    completed_at: Date | null;
  }>> {
    const sessions = await this.sessionRepo.find({
      where: status ? { status } : {},
      select: [
        'id',
        'child_id',
        'status',
        'current_beat',
        'blueprint',
        'created_at',
        'completed_at',
      ],
      order: { created_at: 'DESC' },
      take: limit,
      skip: offset,
    });

    return sessions.map(s => ({
      id: s.id,
      child_id: s.child_id,
      title: s.blueprint?.title ?? null,
      status: s.status,
      current_beat: s.current_beat,
      created_at: s.created_at,
      completed_at: s.completed_at ?? null,
    }));
  }
}
