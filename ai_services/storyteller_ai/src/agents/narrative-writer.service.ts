import { Injectable, Logger } from '@nestjs/common';
import { AiService } from '../ai/ai.service';
import { CharacterBlueprint, BeatPlan } from './story-architect.service';
import { CharacterInfo } from '../world-state/entities/world-state.entity';

export interface NarrativeInput {
  beat_plan: BeatPlan;
  characters: CharacterBlueprint[] | CharacterInfo[];
  setting: string;
  plot_so_far: string;
  child_choices: string[];
  value_focus: string;
  age_group: string;
}

export interface NarrativeOutput {
  narrative_text: string;
  choice_prompt: string;
  choice_options: string[];
}

// Merged from ChildAdapterService — applied directly in the prompt so we skip a redundant LLM call
const AGE_GUIDELINES: Record<string, string> = {
  '4-6':
    'Sentences: 5–8 words max. Vocabulary: 1–2 syllable words only. Concepts: very concrete and literal. No abstract ideas.',
  '7-9':
    'Sentences: up to 12 words. Vocabulary: clear everyday language. Concepts: simple cause-and-effect, mild moral dilemmas okay.',
  '10-12':
    'Sentences: compound sentences fine. Vocabulary: normal range. Concepts: nuanced emotions and moral complexity are welcome.',
};

@Injectable()
export class NarrativeWriterService {
  private readonly logger = new Logger(NarrativeWriterService.name);

  constructor(private aiService: AiService) {}

  async writeBeat(input: NarrativeInput): Promise<NarrativeOutput> {
    this.logger.log(`Writing beat ${input.beat_plan.beat_number}: ${input.beat_plan.beat_type}`);

    const characterSummary = input.characters
      .map(c => `${c.name} the ${c.species} (${c.role})`)
      .join(', ');

    const ageGuideline = AGE_GUIDELINES[input.age_group] ?? AGE_GUIDELINES['7-9'];

    const system = `You are a children's story writer crafting a personalised, interactive picture-book for a ${input.age_group}-year-old.
Age writing rules: ${ageGuideline}
Safety: no violence, fear, scary imagery, or adult themes. Keep the tone warm, engaging, and age-appropriate.
Always respond with valid JSON. CRITICAL: never use double-quotes inside a JSON string value — use single quotes for all dialogue (e.g. 'Let us go!' not "Let us go!").`;

    // ── Choice directive block ────────────────────────────────────────────────
    // Put this FIRST so the model sees it before any other context.
    // "Beat plan summary" is intentionally labelled a TONE guide, not a plot mandate,
    // so the LLM does not let it override the child's actual choice.
    const choiceDirective = input.child_choices.length > 0
      ? `══ CHILD'S CHOICES — HIGHEST PRIORITY ══
The child made the following decisions. These are NON-NEGOTIABLE. The story content MUST directly follow from them.
${input.child_choices.map(c => `  ▶ ${c}`).join('\n')}

RULE: If ANY part of the beat-tone guide below would contradict these choices, IGNORE that part of the guide and write what the child's decision actually leads to instead.
If the child chose NOT to do something, the story must clearly show they did NOT do it.
══════════════════════════════════════════`
      : `This is the opening beat — no prior choices yet. Introduce the world and characters.`;

    const user = `${choiceDirective}

Write beat ${input.beat_plan.beat_number}/5 (${input.beat_plan.beat_type}).

CHARACTERS: ${characterSummary}
SETTING: ${input.setting}
STORY SO FAR: ${input.plot_so_far || 'The story is just beginning.'}
EMOTIONAL TONE FOR THIS BEAT: ${input.beat_plan.emotional_tone}
VALUE TO REINFORCE: ${input.value_focus || 'kindness and courage'}
AGE GROUP: ${input.age_group} years

WRITING TASK
${
  input.beat_plan.beat_type !== 'resolution'
    ? `Write 2–3 paragraphs. Then write a choice question and exactly 2 distinct options that lead to genuinely different outcomes.`
    : `Write 2–3 paragraphs of satisfying conclusion that honours all the choices the child made. No further choice needed.`
}

Return ONLY this JSON with exactly 3 keys:
{
  "narrative_text": "all paragraphs as ONE string with \\n\\n between them",
  "choice_prompt": "question for the child (non-empty for beats 1-4, empty string for beat 5)",
  "choice_options": ["option A", "option B"]
}

RULES:
- narrative_text is a single flat string — never split into separate JSON keys
- Single quotes for dialogue inside narrative_text
- choice_options must be [] ONLY for beat 5 (resolution). All other beats MUST have exactly 2 options.
- Exactly 3 top-level JSON keys, nothing else`;

    return this.aiService.chat(system, user, true) as Promise<NarrativeOutput>;
  }
}
