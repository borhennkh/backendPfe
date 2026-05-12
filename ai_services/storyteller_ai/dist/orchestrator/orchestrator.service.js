"use strict";
var __decorate = (this && this.__decorate) || function (decorators, target, key, desc) {
    var c = arguments.length, r = c < 3 ? target : desc === null ? desc = Object.getOwnPropertyDescriptor(target, key) : desc, d;
    if (typeof Reflect === "object" && typeof Reflect.decorate === "function") r = Reflect.decorate(decorators, target, key, desc);
    else for (var i = decorators.length - 1; i >= 0; i--) if (d = decorators[i]) r = (c < 3 ? d(r) : c > 3 ? d(target, key, r) : d(target, key)) || r;
    return c > 3 && r && Object.defineProperty(target, key, r), r;
};
var __metadata = (this && this.__metadata) || function (k, v) {
    if (typeof Reflect === "object" && typeof Reflect.metadata === "function") return Reflect.metadata(k, v);
};
var __param = (this && this.__param) || function (paramIndex, decorator) {
    return function (target, key) { decorator(target, key, paramIndex); }
};
var OrchestratorService_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.OrchestratorService = void 0;
const common_1 = require("@nestjs/common");
const typeorm_1 = require("@nestjs/typeorm");
const typeorm_2 = require("typeorm");
const story_session_entity_1 = require("../session/entities/story-session.entity");
const world_state_entity_1 = require("../world-state/entities/world-state.entity");
const story_architect_service_1 = require("../agents/story-architect.service");
const narrative_writer_service_1 = require("../agents/narrative-writer.service");
const scene_director_service_1 = require("../agents/scene-director.service");
const safety_guardian_service_1 = require("../agents/safety-guardian.service");
const child_adapter_service_1 = require("../agents/child-adapter.service");
const memory_keeper_service_1 = require("../agents/memory-keeper.service");
let OrchestratorService = OrchestratorService_1 = class OrchestratorService {
    sessionRepo;
    worldStateRepo;
    storyArchitect;
    narrativeWriter;
    sceneDirector;
    safetyGuardian;
    childAdapter;
    memoryKeeper;
    logger = new common_1.Logger(OrchestratorService_1.name);
    constructor(sessionRepo, worldStateRepo, storyArchitect, narrativeWriter, sceneDirector, safetyGuardian, childAdapter, memoryKeeper) {
        this.sessionRepo = sessionRepo;
        this.worldStateRepo = worldStateRepo;
        this.storyArchitect = storyArchitect;
        this.narrativeWriter = narrativeWriter;
        this.sceneDirector = sceneDirector;
        this.safetyGuardian = safetyGuardian;
        this.childAdapter = childAdapter;
        this.memoryKeeper = memoryKeeper;
    }
    async startSession(input) {
        this.logger.log(`Starting session for child ${input.child_id}, theme: ${input.theme}`);
        const session = await this.sessionRepo.save(this.sessionRepo.create({
            config_id: input.config_id,
            child_id: input.child_id,
            age_group: input.age_group,
            status: 'generating',
            current_beat: 1,
            beats: [],
        }));
        const worldState = await this.worldStateRepo.save(this.worldStateRepo.create({
            session_id: session.id,
            theme: input.theme,
            characters: [],
            setting: '',
            plot_so_far: '',
            child_choices: [],
            moral_lessons: [],
        }));
        this.runGeneration(session, worldState, input).catch((err) => {
            this.logger.error(`Background generation failed for session ${session.id}: ${err.message}`);
        });
        return session;
    }
    async runGeneration(session, worldState, input) {
        try {
            this.logger.log(`[${session.id}] Running StoryArchitect...`);
            const blueprint = await this.storyArchitect.createBlueprint({
                theme: input.theme,
                selected_species: input.selected_species,
                character_count: input.character_count,
                value_focus: input.value_focus,
                age_group: input.age_group,
            });
            worldState.characters = blueprint.characters;
            worldState.setting = blueprint.setting;
            await this.worldStateRepo.save(worldState);
            const beats = [];
            for (const beatPlan of blueprint.beat_plans) {
                this.logger.log(`[${session.id}] Generating beat ${beatPlan.beat_number}/5 (${beatPlan.beat_type})...`);
                const beat = await this.generateOneBeat(beatPlan, worldState, input.value_focus, input.age_group);
                beats.push(beat);
                const updated = await this.memoryKeeper.updateState({
                    beat_number: beatPlan.beat_number,
                    beat_type: beatPlan.beat_type,
                    narrative_text: beat.narrative_text,
                    choice_made: '',
                    current_plot_so_far: worldState.plot_so_far,
                    current_moral_lessons: worldState.moral_lessons,
                    current_child_choices: worldState.child_choices,
                    characters: worldState.characters,
                    value_focus: input.value_focus,
                });
                worldState.plot_so_far = updated.plot_so_far;
                worldState.moral_lessons = updated.moral_lessons;
                await this.worldStateRepo.save(worldState);
            }
            session.beats = beats;
            session.status = 'ready';
            await this.sessionRepo.save(session);
            this.logger.log(`[${session.id}] Ready — all 5 beats generated.`);
        }
        catch (error) {
            this.logger.error(`[${session.id}] Generation failed: ${error.message}`);
            session.status = 'error';
            await this.sessionRepo.save(session);
        }
    }
    async submitChoice(sessionId, beatNumber, choice) {
        const session = await this.sessionRepo.findOne({ where: { id: sessionId } });
        if (!session)
            throw new common_1.NotFoundException(`Session ${sessionId} not found`);
        const worldState = await this.worldStateRepo.findOne({ where: { session_id: sessionId } });
        if (!worldState)
            throw new common_1.NotFoundException(`WorldState for session ${sessionId} not found`);
        session.beats = session.beats.map(b => b.beat_number === beatNumber
            ? { ...b, choice_made: choice, choice_timestamp: new Date().toISOString() }
            : b);
        const currentBeat = session.beats.find(b => b.beat_number === beatNumber);
        const updated = await this.memoryKeeper.updateState({
            beat_number: beatNumber,
            beat_type: currentBeat?.beat_type ?? '',
            narrative_text: currentBeat?.narrative_text ?? '',
            choice_made: choice,
            current_plot_so_far: worldState.plot_so_far,
            current_moral_lessons: worldState.moral_lessons,
            current_child_choices: worldState.child_choices,
            characters: worldState.characters,
            value_focus: '',
        });
        worldState.child_choices = updated.child_choices;
        worldState.moral_lessons = updated.moral_lessons;
        worldState.plot_so_far = updated.plot_so_far;
        await this.worldStateRepo.save(worldState);
        const completed = beatNumber >= 5;
        session.current_beat = completed ? 5 : beatNumber + 1;
        session.status = completed ? 'completed' : 'in_progress';
        if (completed)
            session.completed_at = new Date();
        await this.sessionRepo.save(session);
        const next_beat = completed
            ? null
            : session.beats.find(b => b.beat_number === beatNumber + 1) ?? null;
        return { completed, next_beat };
    }
    async getSession(sessionId) {
        const session = await this.sessionRepo.findOne({ where: { id: sessionId } });
        if (!session)
            throw new common_1.NotFoundException(`Session ${sessionId} not found`);
        return session;
    }
    async getBeat(sessionId, beatNumber) {
        const session = await this.getSession(sessionId);
        const beat = session.beats.find(b => b.beat_number === beatNumber);
        if (!beat)
            throw new common_1.NotFoundException(`Beat ${beatNumber} not found in session ${sessionId}`);
        return beat;
    }
    async getWorldState(sessionId) {
        const ws = await this.worldStateRepo.findOne({ where: { session_id: sessionId } });
        if (!ws)
            throw new common_1.NotFoundException(`WorldState for session ${sessionId} not found`);
        return ws;
    }
    async getLatestSessionByChild(childId) {
        return this.sessionRepo.findOne({
            where: { child_id: childId },
            order: { created_at: 'DESC' },
        });
    }
    async generateOneBeat(beatPlan, worldState, valueFocus, ageGroup) {
        const raw = await this.narrativeWriter.writeBeat({
            beat_plan: beatPlan,
            characters: worldState.characters,
            setting: worldState.setting,
            plot_so_far: worldState.plot_so_far,
            child_choices: worldState.child_choices,
            value_focus: valueFocus,
            age_group: ageGroup,
        });
        const adapted = await this.childAdapter.adapt({
            narrative_text: raw.narrative_text,
            choice_prompt: raw.choice_prompt,
            choice_options: raw.choice_options,
            age_group: ageGroup,
        });
        const safe = await this.safetyGuardian.review({
            narrative_text: adapted.narrative_text,
            choice_prompt: adapted.choice_prompt,
            image_prompt: '',
            age_group: ageGroup,
        });
        if (!safe.safe) {
            this.logger.warn(`Safety issues found in beat ${beatPlan.beat_number}: ${safe.issues.join(', ')}`);
        }
        const finalNarrative = safe.fixed_narrative || adapted.narrative_text;
        const finalChoicePrompt = safe.fixed_choice_prompt || adapted.choice_prompt;
        const scene = await this.sceneDirector.generateScene({
            beat_type: beatPlan.beat_type,
            characters: worldState.characters,
            setting: worldState.setting,
            narrative_text: finalNarrative,
            emotional_tone: beatPlan.emotional_tone,
        });
        return {
            beat_number: beatPlan.beat_number,
            beat_type: beatPlan.beat_type,
            narrative_text: finalNarrative,
            choice_prompt: finalChoicePrompt,
            scene_image_b64: scene.scene_image_b64,
            choice_made: null,
            choice_timestamp: null,
        };
    }
};
exports.OrchestratorService = OrchestratorService;
exports.OrchestratorService = OrchestratorService = OrchestratorService_1 = __decorate([
    (0, common_1.Injectable)(),
    __param(0, (0, typeorm_1.InjectRepository)(story_session_entity_1.StorySession)),
    __param(1, (0, typeorm_1.InjectRepository)(world_state_entity_1.WorldState)),
    __metadata("design:paramtypes", [typeorm_2.Repository,
        typeorm_2.Repository,
        story_architect_service_1.StoryArchitectService,
        narrative_writer_service_1.NarrativeWriterService,
        scene_director_service_1.SceneDirectorService,
        safety_guardian_service_1.SafetyGuardianService,
        child_adapter_service_1.ChildAdapterService,
        memory_keeper_service_1.MemoryKeeperService])
], OrchestratorService);
//# sourceMappingURL=orchestrator.service.js.map