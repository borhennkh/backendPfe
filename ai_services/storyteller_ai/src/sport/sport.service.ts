import { Injectable, Logger } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { SportProfile } from './entities/sport-profile.entity';
import { SportSession } from './entities/sport-session.entity';
import {
  EXERCISE_POOL,
  THEME_EXERCISE_NAMES,
  FITNESS_LEVELS,
  MAX_LEVEL,
  DEFAULT_AGE_GROUP,
  STREAK_BONUS_INTERVAL,
  STREAK_BONUS_CAP,
  STREAK_GRACE_DAYS,
} from './sport.constants';
import { ParentDailyConfig } from '../config/entities/parent-daily-config.entity';
import { StorySession } from '../session/entities/story-session.entity';

@Injectable()
export class SportService {
  private readonly logger = new Logger(SportService.name);

  constructor(
    @InjectRepository(SportProfile)
    private profileRepo: Repository<SportProfile>,
    @InjectRepository(SportSession)
    private sessionRepo: Repository<SportSession>,
    @InjectRepository(ParentDailyConfig)
    private configRepo: Repository<ParentDailyConfig>,
    @InjectRepository(StorySession)
    private storySessionRepo: Repository<StorySession>,
  ) {}

  // ── Profile ────────────────────────────────────────────────────────────────

  async getOrCreateProfile(childId: string): Promise<SportProfile> {
    let profile = await this.profileRepo.findOne({ where: { child_id: childId } });
    if (!profile) {
      profile = this.profileRepo.create({ child_id: childId });
      await this.profileRepo.save(profile);
    }
    return profile;
  }

  async getProfile(childId: string) {
    const profile = await this.getOrCreateProfile(childId);
    const levelCfg = FITNESS_LEVELS[profile.fitness_level];
    return {
      fitness_level: profile.fitness_level,
      total_completions: profile.total_completions,
      current_streak: profile.current_streak,
      best_streak: profile.best_streak,
      completions_at_current_level: profile.completions_at_current_level,
      completions_to_next_level: levelCfg.completions_to_next,
    };
  }

  // ── Daily exercise selection ───────────────────────────────────────────────

  async getDailyExercise(childId: string, storySessionId?: string) {
    const profile = await this.getOrCreateProfile(childId);
    const ageGroup = await this.getAgeGroup(childId);

    // Deterministic daily selection: day-of-year + child hash
    const dayOfYear = this._dayOfYear(new Date());
    const childHash = this._djb2Hash(childId);
    const selectedIndex = (dayOfYear + childHash) % EXERCISE_POOL.length;
    const exercise = EXERCISE_POOL[selectedIndex];

    // Story-themed name if session provided
    let displayName = exercise.name;
    let storyHeroName: string | null = null;
    let storyTheme: string | null = null;

    if (storySessionId) {
      try {
        const storySession = await this.storySessionRepo.findOne({
          where: { id: storySessionId },
        });
        if (storySession?.blueprint) {
          const protagonist = storySession.blueprint.characters?.find(
            (c) => c.role === 'protagonist',
          );
          storyHeroName = protagonist?.name ?? null;

          const config = await this.configRepo.findOne({
            where: { id: storySession.config_id },
          });
          storyTheme = config?.narrative_tone ?? config?.active_theme ?? null;

          if (storyTheme && THEME_EXERCISE_NAMES[storyTheme]?.[exercise.id]) {
            displayName = THEME_EXERCISE_NAMES[storyTheme][exercise.id];
          }
        }
      } catch (err) {
        this.logger.warn(`Could not load story session for theming: ${err.message}`);
      }
    }

    const targetReps = this._computeTargetReps(profile.fitness_level, profile.current_streak, ageGroup);

    // Check if already completed today
    const todayStr = new Date().toISOString().split('T')[0];
    const alreadyDone = profile.last_activity_date === todayStr;

    // Build wheel options: all 3 exercises, selected is at selectedIndex
    const wheelOptions = EXERCISE_POOL.map((e, i) => ({
      id: e.id,
      name: i === selectedIndex ? displayName : e.name,
      emoji: e.emoji,
    }));

    return {
      exercise: {
        id: exercise.id,
        display_name: displayName,
        emoji: exercise.emoji,
        steps: exercise.steps,
        target_reps: targetReps,
        game_type: exercise.game_type,
      },
      wheel_options: wheelOptions,
      selected_index: selectedIndex,
      story_hero_name: storyHeroName,
      fitness_level: profile.fitness_level,
      current_streak: profile.current_streak,
      already_completed_today: alreadyDone,
    };
  }

  // ── Complete session ───────────────────────────────────────────────────────

  async completeSession(data: {
    child_id: string;
    exercise_id: string;
    actual_reps: number;
    target_reps: number;
    story_session_id?: string;
  }) {
    const profile = await this.getOrCreateProfile(data.child_id);
    const levelBefore = profile.fitness_level;

    // Update streak
    this._updateStreak(profile);

    // Increment totals
    profile.total_completions += 1;
    profile.completions_at_current_level += 1;

    // Level-up check
    const levelCfg = FITNESS_LEVELS[profile.fitness_level];
    let levelUp = false;
    if (
      levelCfg.completions_to_next !== null &&
      profile.completions_at_current_level >= levelCfg.completions_to_next &&
      profile.fitness_level < MAX_LEVEL
    ) {
      profile.fitness_level += 1;
      profile.completions_at_current_level = 0;
      levelUp = true;
    }

    await this.profileRepo.save(profile);

    // Persist sport session
    const exercise = EXERCISE_POOL.find((e) => e.id === data.exercise_id);
    const sportSession = this.sessionRepo.create({
      child_id: data.child_id,
      exercise_id: data.exercise_id,
      display_name: exercise?.name ?? data.exercise_id,
      target_reps: data.target_reps,
      actual_reps: data.actual_reps,
      story_session_id: data.story_session_id ?? null,
      level_before: levelBefore,
      level_after: profile.fitness_level,
    });
    await this.sessionRepo.save(sportSession);

    const ageGroup = await this.getAgeGroup(data.child_id);
    const nextReps = this._computeTargetReps(profile.fitness_level, profile.current_streak, ageGroup);

    return {
      session_id: sportSession.id,
      level_up: levelUp,
      old_level: levelBefore,
      new_level: profile.fitness_level,
      current_streak: profile.current_streak,
      best_streak: profile.best_streak,
      total_completions: profile.total_completions,
      next_target_reps: nextReps,
    };
  }

  // ── History ────────────────────────────────────────────────────────────────

  async getHistory(childId: string, limit = 30) {
    return this.sessionRepo.find({
      where: { child_id: childId },
      order: { completed_at: 'DESC' },
      take: limit,
    });
  }

  // ── Helpers ────────────────────────────────────────────────────────────────

  private async getAgeGroup(childId: string): Promise<string> {
    try {
      const config = await this.configRepo.findOne({
        where: { child_id: childId },
        order: { created_at: 'DESC' },
      });
      return config?.age_group ?? DEFAULT_AGE_GROUP;
    } catch {
      return DEFAULT_AGE_GROUP;
    }
  }

  private _computeTargetReps(level: number, streak: number, ageGroup: string): number {
    const lvlCfg = FITNESS_LEVELS[level] ?? FITNESS_LEVELS[1];
    const base = lvlCfg.reps[ageGroup] ?? lvlCfg.reps[DEFAULT_AGE_GROUP];
    const streakBonus = Math.min(Math.floor(streak / STREAK_BONUS_INTERVAL), STREAK_BONUS_CAP);
    return base + streakBonus;
  }

  private _updateStreak(profile: SportProfile): void {
    const todayStr = new Date().toISOString().split('T')[0];
    if (profile.last_activity_date === todayStr) {
      // Already done today — don't double-count
      return;
    }

    if (profile.last_activity_date) {
      const lastDate = new Date(profile.last_activity_date);
      const today = new Date(todayStr);
      const daysDiff = Math.round((today.getTime() - lastDate.getTime()) / 86_400_000);

      if (daysDiff <= STREAK_GRACE_DAYS + 1) {
        profile.current_streak += 1;
      } else {
        profile.current_streak = 1;
      }
    } else {
      profile.current_streak = 1;
    }

    if (profile.current_streak > profile.best_streak) {
      profile.best_streak = profile.current_streak;
    }

    profile.last_activity_date = todayStr;
  }

  private _dayOfYear(date: Date): number {
    const start = new Date(date.getFullYear(), 0, 0);
    const diff = date.getTime() - start.getTime();
    return Math.floor(diff / 86_400_000);
  }

  private _djb2Hash(str: string): number {
    let hash = 5381;
    for (let i = 0; i < str.length; i++) {
      hash = (hash * 33) ^ str.charCodeAt(i);
    }
    return Math.abs(hash);
  }
}
