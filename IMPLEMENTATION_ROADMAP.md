# Implementation Roadmap — Storyteller Redesign
> Read STORYTELLER_REDESIGN.md first for full context on why each decision was made.
> This document is the step-by-step build plan. Check off tasks as you complete them.

---

## Quick Reference — What Changes vs. What Stays

### KEEP (don't touch these)
| File | Why |
|---|---|
| `src/config/config.controller.ts` | Parent config API stays the same |
| `src/config/config.service.ts` | Keep — add one event emit after save |
| `src/config/entities/parent-daily-config.entity.ts` | Keep — add 2 nullable fields |
| `src/safety/safety.service.ts` | Species/place definitions feed into agent prompts |
| `src/story/entities/generated-story.entity.ts` | Final assembled story storage stays |
| `src/story/story.controller.ts` | Library + detail endpoints stay |
| `app.module.ts` | Already on PostgreSQL ✅ |

### REPLACE (refactor these)
| File | What changes |
|---|---|
| `src/ai/ai.service.ts` | Mistral → Groq SDK. Completely rewrite. |
| `src/story/story.service.ts` | Beat-by-beat logic replaces batch generation |

### DEPRECATE (stop using, keep files for now)
| File | Why deprecated |
|---|---|
| `src/scene/scene.service.ts` | Scene selection replaced by AI generation |
| `src/scene/scene.controller.ts` | `/scene/select` and `/scene/active` endpoints no longer called |
| `src/reflection/reflection.service.ts` | Reflection-per-scene pattern gone |
| `src/reflection/reflection.controller.ts` | `/reflection` endpoint no longer called by child app |

### CREATE (new files)
All listed per phase below.

---

## Phase 1 — Infrastructure Setup
**Goal:** Connect to Groq and HuggingFace. Confirm both work before building anything else.
**Time estimate:** 1 day

### Step 1.1 — Install Groq SDK
```bash
cd ai_services/storyteller_ai
npm install groq-sdk
```

### Step 1.2 — Add environment variables
Add to your `.env` file (and Docker env):
```
GROQ_API_KEY=your_groq_key_here
HF_API_URL=https://api-inference.huggingface.co/models/YOUR_USERNAME/YOUR_MODEL_NAME
HF_API_KEY=your_hf_token_here
```
Get Groq key: https://console.groq.com (free, instant signup)
Get HF token: https://huggingface.co/settings/tokens

### Step 1.3 — Rewrite AiService for Groq
**File:** `src/ai/ai.service.ts` — delete current content, rewrite.

The new service needs two methods:
- `chat(systemPrompt, userPrompt, jsonMode: boolean)` → calls Groq, returns parsed response
- `generateImage(prompt, negativePrompt)` → calls HF Spaces endpoint, returns image URL or base64

Model to use: `llama-3.1-8b-instant` (fastest free model on Groq)
JSON mode: set `response_format: { type: "json_object" }` when you need structured output.

### Step 1.4 — Test connections
Write a quick test endpoint `GET /health/ai` that:
1. Sends a simple "say hello" message to Groq → logs response
2. Sends a test prompt to HF → logs image received

**Do not proceed to Phase 2 until both connections work.**

---

## Phase 2 — New Database Entities
**Goal:** Add the two new tables needed for the new flow without breaking existing ones.
**Time estimate:** 1 day

### Step 2.1 — Add fields to ParentDailyConfig
**File:** `src/config/entities/parent-daily-config.entity.ts`

Add these two nullable columns:
```
session_id: string (uuid, nullable) — links to StorySession once generated
age_group: string (nullable, default '7-8') — new field from parent config
```

### Step 2.2 — Create StorySession entity
**New file:** `src/session/entities/story-session.entity.ts`

Fields:
```
id: uuid (primary)
config_id: uuid — links to ParentDailyConfig
child_id: uuid
status: string — 'generating' | 'ready' | 'active' | 'completed'
blueprint: jsonb — full output from Story Architect agent
beats: jsonb — array of { beat_order, child_input, paragraph, choices, image_url }
moral_choice: string (nullable) — what child chose at beat 3: 'helped' | 'walked_away'
created_at: timestamp
updated_at: timestamp
```

The `beats` jsonb column stores the entire session progression as it builds up.
Each beat entry gets appended as the child plays.

### Step 2.3 — Create WorldState entity
**New file:** `src/world-state/entities/world-state.entity.ts`

Fields:
```
id: uuid (primary)
child_id: uuid (unique — one world state per child)
characters_met: jsonb — array of { name, species, trait, session_id, created_at }
places_visited: text[] — list of place names
moral_choices: jsonb — array of { session_id, beat3_choice, value, date }
avg_input_complexity: float (default 0.5) — rolling average
preferred_themes: text[] — themes child has engaged most with
updated_at: timestamp
```

### Step 2.4 — Register new entities in AppModule
Add both new entities to the TypeORM `entities` config in `app.module.ts`.
TypeORM with `synchronize: true` will auto-create the tables on restart.

---

## Phase 3 — Agent Services
**Goal:** Build all 6 agents as injectable NestJS services.
**Time estimate:** 3–4 days

Create the folder: `src/agents/`

Each agent is a `@Injectable()` service with one primary method.
All agents that need LLM access receive `AiService` via constructor injection.

---

### Step 3.1 — Story Architect Agent
**New file:** `src/agents/story-architect.agent.ts`

**Method:** `generateBlueprint(config: ParentDailyConfig): Promise<SessionBlueprint>`

This agent makes ONE Groq call with JSON mode enabled.

**System prompt you need to write (this is your intellectual work):**
Design a prompt that instructs the model to:
- Act as a children's story architect for ages [age_group]
- Output ONLY valid JSON matching the SessionBlueprint schema
- All content: positive, safe, no fear/violence/dark themes
- The moral dilemma MUST embody the value: [value_focus]
- Characters MUST be of species: [selected_species]
- Vocabulary appropriate for age [age_group]

**Output schema (SessionBlueprint):**
```typescript
{
  character_name: string,
  character_traits: string[],
  beat_descriptions: string[],        // 5 items, abstract scene summaries
  image_prompts: string[],            // 5 items, visual descriptions for ControlNet
  beat1_choices: string[],            // 3 choices for beat 1
  moral_dilemma: string,              // the Beat 3 question
  moral_dilemma_value: string,        // the value being tested
  story_opening: string               // first paragraph, already written (50 words)
}
```

---

### Step 3.2 — Scene Director Agent
**New file:** `src/agents/scene-director.agent.ts`

**Method:** `generateSceneImages(imagePrompts: string[], species: string[]): Promise<string[]>`

This agent does two things:
1. For each of the 5 image prompts from the blueprint, enrich it:
   - Add style anchor: `"children's book illustration, soft watercolor, flat design, bright colors, friendly characters"`
   - Add negative prompt: `"realistic, photorealistic, dark, scary, violence, blood, adult, horror, uncanny, text, words"`
   - Add variation seed from these lists (pick randomly):
     - Time: `["morning", "golden afternoon", "sunset", "misty dawn"]`
     - Mood: `["warm", "adventurous", "peaceful", "curious"]`

2. Call `aiService.generateImage(enrichedPrompt, negativePrompt)` for all 5 IN PARALLEL using `Promise.all()`

Returns array of 5 image URLs/base64 strings.

---

### Step 3.3 — Narrative Writer Agent
**New file:** `src/agents/narrative-writer.agent.ts`

**Two methods:**

`writeBeatParagraph(context: BeatContext): Promise<string>`
- Called for beats 1, 2, 3, 5
- Context includes: blueprint, story_so_far (array of previous paragraphs), child_input, world_state, age_group, beat_number
- Returns one paragraph (80–120 words for age 7–8)

`polishEnding(childRawText: string, storySoFar: string[]): Promise<string>`
- Called specifically for beat 5
- Takes child's raw ending words, returns polished final paragraph
- System prompt MUST say: preserve ALL of the child's ideas, only improve language

**Important for beat 4:**
Generate BOTH consequence paragraphs in parallel (before child chooses):
```typescript
const [helpedParagraph, walkedAwayParagraph] = await Promise.all([
  this.writeBeatParagraph({ ...context, child_input: 'helped' }),
  this.writeBeatParagraph({ ...context, child_input: 'walked_away' })
]);
```
Cache both. Serve the correct one instantly when child chooses.

---

### Step 3.4 — Safety Guardian Agent
**New file:** `src/agents/safety-guardian.agent.ts`

**No LLM needed.** Rule-based only.

**Method:** `reviewText(text: string): { approved: boolean; reason?: string }`

Check for presence of these word categories (build a list):
- Violence: `['kill', 'dead', 'blood', 'hurt', 'wound', 'stab', 'punch', 'hit', 'scream in pain']`
- Fear: `['terrified', 'nightmare', 'monster', 'horror', 'demon', 'devil', 'curse']`
- Adult: `['hate', 'stupid', 'idiot', 'ugly']`

If any match found → `{ approved: false, reason: 'contains unsafe word: ...' }`
Otherwise → `{ approved: true }`

Also add a max-length check: if paragraph > 200 words → rejected (too long for children).

---

### Step 3.5 — Child Adapter Agent
**New file:** `src/agents/child-adapter.agent.ts`

**No LLM needed.** Heuristic math only.

**Method:** `analyze(childInput: string, currentComplexity: number): AdaptationSignal`

Calculate:
```
wordCount = childInput.split(' ').length
uniqueWords = new Set(childInput.toLowerCase().split(' ')).size
vocabularyRichness = uniqueWords / wordCount
sentenceCount = (childInput.match(/[.!?]/g) || []).length
complexityScore = (wordCount * 0.4) + (vocabularyRichness * 0.4) + (sentenceCount * 0.2)
```

Rolling average with previous sessions: `newAvg = (currentComplexity * 0.7) + (complexityScore * 0.3)`

Return:
- `'simplify'` if complexityScore < 0.3
- `'increase'` if complexityScore > 0.7
- `'maintain'` otherwise

---

### Step 3.6 — Memory Keeper Agent
**New file:** `src/agents/memory-keeper.agent.ts`

**No LLM needed.** Database operations only.

**Methods:**
- `getWorldState(childId: string): Promise<WorldState>` — fetch or create if first session
- `updateWorldState(childId: string, sessionData: SessionUpdateData): Promise<void>` — called at session end

`SessionUpdateData` shape:
```typescript
{
  new_characters: { name: string, species: string, trait: string }[],
  new_places: string[],
  moral_choice: { choice: string, value: string },
  input_complexity: number
}
```

---

## Phase 4 — Orchestrator Service
**Goal:** Wire all agents into a coordinated flow.
**Time estimate:** 2 days

### Step 4.1 — Create OrchestratorService
**New file:** `src/orchestrator/orchestrator.service.ts`

**Two main methods:**

#### `prepareSession(config: ParentDailyConfig): Promise<void>`
Called when parent saves config. Runs in background (don't await from controller).

```
1. Create StorySession record with status 'generating'
2. Call StoryArchitectAgent.generateBlueprint(config)
3. Call SceneDirectorAgent.generateSceneImages(blueprint.image_prompts) [parallel internally]
4. For each image: call SafetyGuardian.reviewImage() — if rejected, retry once with stricter prompt
5. Store blueprint + images in StorySession.beats structure
6. Pre-generate Beat 4 both consequence paragraphs (store in session)
7. Update StorySession.status = 'ready'
```

#### `processBeat(sessionId: string, beatOrder: number, childInput: string): Promise<BeatResult>`
Called when child submits each beat.

```
1. Load StorySession + WorldState
2. [PARALLEL] NarrativeWriterAgent.writeBeatParagraph() + ChildAdapterAgent.analyze()
3. SafetyGuardian.reviewText(paragraph) — if rejected, retry with stricter constraints
4. If beat 3: store both consequence paragraphs (pre-generated already), wait for child choice
5. If beat 5: use polishEnding() instead of writeBeatParagraph()
6. Append beat to StorySession.beats array, save
7. Store adaptation signal for next beat
8. Return: { paragraph, next_beat_prompt, next_beat_choices, image_url }
```

#### `finalizeSession(sessionId: string): Promise<GeneratedStory>`
Called after beat 5 is complete.

```
1. Assemble all 5 paragraphs from session.beats
2. Create GeneratedStory record (same entity as before, stays compatible)
3. Call MemoryKeeperAgent.updateWorldState()
4. Update StorySession.status = 'completed'
5. Return assembled story
```

### Step 4.2 — Create OrchestratorModule
**New file:** `src/orchestrator/orchestrator.module.ts`

Import: AiModule, all agent services, SessionModule, WorldStateModule, StoryModule, SafetyModule.

---

## Phase 5 — Session API
**Goal:** New endpoints for the child app's beat-by-beat flow.
**Time estimate:** 2 days

### Step 5.1 — Create SessionModule
**New files:**
- `src/session/session.module.ts`
- `src/session/session.controller.ts`
- `src/session/session.service.ts`

### Step 5.2 — New Endpoints

| Method | Endpoint | Caller | What it does |
|---|---|---|---|
| `GET` | `/session/status/:childId` | Child app on open | Returns `{ ready: bool, session_id }` |
| `POST` | `/session/start/:childId` | Child app to begin | Returns beat 1 image + opening paragraph + 3 choices |
| `POST` | `/session/beat` | Child app per beat | Body: `{ session_id, beat_order, child_input }` → returns paragraph + next prompt |
| `POST` | `/session/choice` | Child app at beat 3 | Body: `{ session_id, choice: 'helped'|'walked_away' }` → returns correct paragraph |
| `POST` | `/session/finish` | Child app after beat 5 | Body: `{ session_id }` → triggers finalization, returns story_id |

### Step 5.3 — Update ConfigService
**File:** `src/config/config.service.ts`

In `createConfig()`, after saving the config, call:
```typescript
this.orchestratorService.prepareSession(savedConfig)  // fire and forget, no await
```

This triggers background pre-generation immediately when parent saves.

### Step 5.4 — Keep Existing Story Endpoints
`GET /story/library/:childId` and `GET /story/:id` — no changes needed.
These still read from `GeneratedStory` which `finalizeSession()` still writes to.

---

## Phase 6 — Child App (Flutter)
**Goal:** Replace the old scene+reflection+polling flow with the new beat-by-beat flow.
**Time estimate:** 3 days

**File:** `project/lib/core/services/story_ai_service.dart`

Replace old methods with:
- `checkSessionReady(childId)` → `GET /session/status/:childId`
- `startSession(childId)` → `POST /session/start/:childId`
- `submitBeat(sessionId, beatOrder, input)` → `POST /session/beat`
- `submitMoralChoice(sessionId, choice)` → `POST /session/choice`
- `finishSession(sessionId)` → `POST /session/finish`

---

### New Screens

**Replace** `features/story/screens/active_scene_screen.dart` with:
**New file:** `features/story/screens/beat_screen.dart`

Flow:
1. On open: call `checkSessionReady()` — if not ready, show loading/waiting screen
2. Call `startSession()` — show beat 1 image + opening paragraph + 3 choice buttons
3. Child picks or types → call `submitBeat()` → show returned paragraph → show beat 2
4. Repeat for beats 2–3
5. At beat 3: show moral dilemma → show two clear choice buttons → call `submitMoralChoice()`
6. Continue beats 4–5
7. At beat 5: show free-text input for child's ending → call `submitBeat()` with their text
8. Call `finishSession()` → navigate to story reader with returned story_id

**Remove** `features/story/screens/generated_story_screen.dart`
No more polling. Story builds live.

**Keep** `features/story/story_screen.dart`
Just update it to receive beats progressively if needed.

---

## Phase 7 — Parent App (Flutter)
**Goal:** Show moral choice data in parent dashboard.
**Time estimate:** 1 day

**File:** `project_parent1/lib/screens/daily_config_screen.dart`

Remove: species/scene selection UI elements that are no longer relevant (scene set picking).
Keep: theme, value, species, age group, character count.
Add: `age_group` field (dropdown: 5-6, 7-8, 9-10, 11-12).

**New screen:** `project_parent1/lib/screens/child_story_history_screen.dart`

Fetch from `GET /story/library/:childId` (existing endpoint).
For each story, show:
- Story title + date
- The moral choice made at beat 3 (e.g. "chose to help the dragon")
- Theme and value

This comes from the `GeneratedStory` entity — add `moral_choice` field to it when `finalizeSession()` saves.

---

## Phase 8 — End-to-End Test
**Goal:** One full session working before calling it done.
**Time estimate:** 1 day

Test checklist:
- [ ] Parent saves config → session status becomes 'generating' immediately
- [ ] After ~30 seconds → session status becomes 'ready' (images generated)
- [ ] Child app opens → beat 1 image + paragraph + 3 choices appear instantly
- [ ] Child picks choice → beat 1 paragraph appears in < 3 seconds
- [ ] Beats 2–3 continue correctly with contextual content
- [ ] Beat 3 moral dilemma appears, child chooses, correct consequence shown instantly
- [ ] Beat 5 free text polished correctly
- [ ] Final story saved and visible in library
- [ ] Parent dashboard shows moral choice
- [ ] Two sessions with same config produce different stories

---

## Build Order Summary

```
Phase 1 (Day 1)     → Groq + HF connected, tested
Phase 2 (Day 1–2)   → New DB entities created, tables exist
Phase 3 (Day 2–6)   → All 6 agents built and unit-tested individually
Phase 4 (Day 6–8)   → Orchestrator wires agents together
Phase 5 (Day 8–10)  → New session API endpoints live
Phase 6 (Day 10–13) → Child app updated
Phase 7 (Day 13–14) → Parent app updated
Phase 8 (Day 14–15) → Full end-to-end test
```

Total: ~15 working days

---

## Environment Variables Needed

```env
# Existing (keep)
DB_HOST=
DB_PORT=5434
DB_USER=admin
DB_PASSWORD=admin
DB_NAME=storytellerdb

# Replace
# MISTRAL_API_KEY=... (no longer needed)

# Add
GROQ_API_KEY=
HF_API_KEY=
HF_API_URL=https://api-inference.huggingface.co/models/YOUR_USERNAME/YOUR_MODEL

# Optional: if HF Spaces (Gradio) use this instead
HF_SPACES_URL=https://YOUR_USERNAME-YOUR_SPACE.hf.space/predict
```

---

## Key Design Rules to Remember While Coding

1. **Orchestrator never generates content** — it only routes and coordinates
2. **All LLM calls must have JSON mode ON** when you need structured output
3. **Beat 4 paragraphs are pre-generated in parallel during beat 3** — never wait for them at choice time
4. **Safety Guardian runs on EVERY text output** before it reaches the child — no exceptions
5. **Memory Keeper runs at session END only** — don't write world state mid-session
6. **`prepareSession()` is always fire-and-forget** — never block the parent config response
7. **The old `/reflection`, `/scene/select`, `/scene/active` endpoints stay in the code** but the Flutter apps stop calling them — remove later after confirming nothing depends on them

---

*Roadmap created: 2026-04-25*
*Start with Phase 1. Do not skip ahead.*
