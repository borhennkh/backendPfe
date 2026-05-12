export interface ExerciseDefinition {
  id: string;
  name: string;
  emoji: string;
  game_type: 'frogJump' | 'treasureLift' | 'pushEnemy';
  steps: string[];
}

export const EXERCISE_POOL: ExerciseDefinition[] = [
  {
    id: 'jumping_jack',
    name: 'Jumping Jacks',
    emoji: '⭐',
    game_type: 'frogJump',
    steps: [
      'Stand with your feet together',
      'Jump out and raise your arms up high',
      'Jump back in and bring your arms down',
      "That's one! You're doing great!",
    ],
  },
  {
    id: 'squat',
    name: 'Air Squat',
    emoji: '🦵',
    game_type: 'treasureLift',
    steps: [
      'Stand with your feet shoulder-width apart',
      'Bend your knees and sit back slowly',
      'Go as low as you can!',
      "Push up to stand. That's one rep!",
    ],
  },
  {
    id: 'sumo_high_pull',
    name: 'Sumo High Pull',
    emoji: '💪',
    game_type: 'pushEnemy',
    steps: [
      'Stand wide with feet apart',
      'Squat down low like a superhero',
      'Stand up and pull your arms up high',
      "That's one! You're a champion!",
    ],
  },
];

// Story-themed exercise display names keyed by ParentDailyConfig.active_theme
export const THEME_EXERCISE_NAMES: Record<string, Record<string, string>> = {
  Mischief: {
    jumping_jack: 'Mischief Leaps',
    squat: 'Sneaky Crouch',
    sumo_high_pull: 'Trickster Lift',
  },
  Discovery: {
    jumping_jack: 'Explorer Jumps',
    squat: 'Mountain Sit',
    sumo_high_pull: 'Treasure Pull',
  },
  Courage: {
    jumping_jack: 'Brave Jumps',
    squat: 'Hero Stance',
    sumo_high_pull: 'Warrior Pull',
  },
  'Facing Fear': {
    jumping_jack: 'Fear Crusher Jumps',
    squat: 'Warrior Squat',
    sumo_high_pull: 'Champion Pull',
  },
};

// Fitness level config: reps per age group and completions needed to advance
export interface FitnessLevelConfig {
  completions_to_next: number | null; // null = max level
  reps: Record<string, number>; // age_group -> target reps
}

export const FITNESS_LEVELS: Record<number, FitnessLevelConfig> = {
  1:  { completions_to_next: 3,  reps: { '4-6': 5,  '7-9': 8,  '10-12': 10 } },
  2:  { completions_to_next: 5,  reps: { '4-6': 6,  '7-9': 10, '10-12': 12 } },
  3:  { completions_to_next: 7,  reps: { '4-6': 7,  '7-9': 12, '10-12': 15 } },
  4:  { completions_to_next: 10, reps: { '4-6': 8,  '7-9': 14, '10-12': 18 } },
  5:  { completions_to_next: 12, reps: { '4-6': 10, '7-9': 16, '10-12': 20 } },
  6:  { completions_to_next: 15, reps: { '4-6': 12, '7-9': 18, '10-12': 22 } },
  7:  { completions_to_next: 18, reps: { '4-6': 13, '7-9': 20, '10-12': 25 } },
  8:  { completions_to_next: 20, reps: { '4-6': 15, '7-9': 22, '10-12': 28 } },
  9:  { completions_to_next: 22, reps: { '4-6': 16, '7-9': 24, '10-12': 30 } },
  10: { completions_to_next: null, reps: { '4-6': 18, '7-9': 25, '10-12': 35 } },
};

export const MAX_LEVEL = 10;
export const DEFAULT_AGE_GROUP = '7-9';
// +1 rep per 7-day streak milestone, capped at +5
export const STREAK_BONUS_INTERVAL = 7;
export const STREAK_BONUS_CAP = 5;
// Miss 2+ consecutive days → streak resets (1-day grace)
export const STREAK_GRACE_DAYS = 1;
