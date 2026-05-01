# Storyteller Feature — Full Redesign Design Document

> This document captures all architectural, product, and infrastructure decisions
> made before implementation. Read this before writing any code.

---

## Table of Contents

1. [Current System — What Exists](#1-current-system--what-exists)
2. [Why the Current System is Weak](#2-why-the-current-system-is-weak)
3. [The New Design — Option B Smart & Balanced](#3-the-new-design--option-b-smart--balanced)
4. [Multi-Agent Architecture](#4-multi-agent-architecture)
5. [Technology Stack Decisions](#5-technology-stack-decisions)
6. [Infrastructure & Where Things Run](#6-infrastructure--where-things-run)
7. [Full Session Workflow](#7-full-session-workflow)
8. [Scalability Analysis](#8-scalability-analysis)
9. [Child Psychology Principles](#9-child-psychology-principles)
10. [What Makes This Impressive](#10-what-makes-this-impressive)
11. [Implementation Roadmap](#11-implementation-roadmap)

---

## 1. Current System — What Exists

### How it works today

1. Parent configures: theme, value focus, species, character count
2. Backend selects a **pre-made scene set** matching the theme
3. Child views each scene image and types what they see
4. After all scenes are described, AI (Mistral API) generates one story from all descriptions
5. Child reads the generated story

### Current tech stack
- Backend: NestJS microservice (`ai_services/storyteller_ai`)
- LLM: Mistral API (`api.mistral.ai`)
- Scene images: manually created and stored in DB
- Child app: Flutter (`project/lib/features/story/`)
- Parent app: Flutter (`project_parent1/lib/screens/daily_config_screen.dart`)

---

## 2. Why the Current System is Weak

### Intelligence
- AI is used as a **batch processor**, not an intelligence layer
- AI has zero influence on what happens *during* the experience
- No feedback loop, no adaptation, no real-time response
- Intelligence is entirely post-hoc (only after all input is collected)

### Engagement
- Interaction model: **describe → wait → read** — passive at both ends
- "What do you see?" is observational, not imaginative — child reports, not creates
- Child is a data source, not a co-author
- Story happens *to* them, not *with* them

### Scalability
- Entire system bottlenecked by pre-made scene sets
- Every new theme requires manually creating, tagging, uploading scenes
- Once a child has seen a scene set, it is spent — zero replayability
- No variation, no recombination, no procedural diversity

### Learning Value
- Child descriptions are discarded into a prompt and not used pedagogically
- No comprehension check, no vocabulary building, no progressive challenge
- Value focus appears in the story but is never discussed or reflected on by the child
- Educational decoration, not educational design

---

## 3. The New Design — Option B Smart & Balanced

### Core Concept: The Storytelling Turn

> Instead of "describe all scenes → generate story",
> the interaction becomes a series of turns where the child makes small creative
> decisions and the AI responds incrementally, building the story live.

The child is a **co-author**, not a data source.

### The 5-Beat Structure

Each session is structured as 5 narrative beats. The AI generates content at
every beat, not just at the end.

---

#### Beat 1 — The Encounter
- Scene image shown (pre-generated for this session)
- AI has written an opening paragraph: *"One morning, [character] arrived somewhere new..."*
- Child sees: **"What kind of place is this?"**
- Options (AI-generated): 3 choices + free text option
- Child picks or types → AI immediately writes Beat 1 paragraph
- Child reads what they just created

#### Beat 2 — The Obstacle
- New scene image shown
- AI generates a contextually appropriate obstacle based on what the child chose in Beat 1
- Child sees: *"Something unexpected happens. What does your character notice?"*
- Options or free input
- AI writes Beat 2 paragraph continuing the story

#### Beat 3 — The Value Beat (most important)
- New scene image shown
- AI generates a **moral dilemma** tied to the parent's value focus
- Example: *"The dragon is scared, not angry. Your character can help it or walk away."*
- Child makes a **binary moral choice**
- This choice is stored separately → shown to parent in dashboard
- AI generates Beat 3 paragraph reflecting the choice

#### Beat 4 — The Consequence
- Story branches here based on Beat 3 choice
- "Helped" path → different paragraph than "didn't help" path
- Both paragraphs pre-generated during Beat 3 (while child is reading the dilemma)
- Correct one served instantly when child chooses — zero wait time

#### Beat 5 — The Resolution
- Child writes the ending in their own words (free text, 1–3 sentences)
- AI **polishes** the child's ending into the final paragraph
- Child's ideas preserved, language elevated
- Child authored the ending with their own imagination

### Final Story Assembly
- 5 beat paragraphs + 5 scene images = complete story
- Saved to child's library
- Unique because: location was their choice, moral decision was theirs, ending was theirs

### Parent Dashboard Addition
- Parent sees: which moral choice their child made at Beat 3
- Example: *"Your child chose to help the dragon"*
- Natural conversation starter at home
- Tracks value development over time across sessions

### What Makes This Intelligent
- AI responds in real time to each child input (not just at the end)
- Story branches based on the child's moral choice
- No two stories are the same even with identical parent config
- The child experiences authorship, not consumption
- The value is **lived through the story**, not appended to it

---

## 4. Multi-Agent Architecture

### The Core Principle
> All agents run on one LLM with different system prompts.
> What makes each agent different is its role, its instructions, and its context.
> The orchestrator decides what to call — it does not generate content itself.

### The 6 Agents

---

#### Orchestrator (no LLM — pure routing logic)
- Receives events: parent config saved, child beat submitted
- Breaks tasks into subtasks
- Routes to the correct agent
- Runs agents in parallel where possible
- Retries if Safety Guardian rejects output
- Never generates content

---

#### Agent 1 — Story Architect
**Triggered by:** Parent config saved (runs in background)
**Model:** Llama 3.1 8B via Groq

**Input:** `{ theme, value, species[], age_group, character_count }`

**Output (JSON):**
```json
{
  "session_id": "uuid",
  "character_name": "Zara",
  "character_traits": ["curious", "brave"],
  "beat_descriptions": [
    "A mysterious glowing forest at dusk",
    "A locked bridge guarded by an old creature",
    "...",
    "...",
    "..."
  ],
  "image_prompts": [
    "children's book illustration, soft watercolor, glowing forest at dusk, friendly fairy character, bright colors",
    "...",
    "...",
    "...",
    "..."
  ],
  "beat1_choices": [
    "A glowing forest where the trees whisper",
    "A dusty marketplace full of strange creatures",
    "A floating island above the clouds"
  ],
  "moral_dilemma": "The dragon is not angry — it is scared and lost. Your character can stop to help it find its way home, or keep walking to reach the treasure faster.",
  "moral_dilemma_value": "friendship"
}
```

---

#### Agent 2 — Scene Director
**Triggered by:** Story Architect output (runs immediately after)
**Model:** Llama 3.1 8B via Groq

**Input:** Story Architect's 5 image prompts + parent species config

**What it does:**
- Enriches each prompt with visual consistency anchors (same art style across all 5)
- Adds variation seeds: time of day, weather, mood (randomly sampled from safe lists)
- Adds negative prompts: `"realistic, photorealistic, dark, scary, violence, blood, adult, horror, uncanny, text"`
- Assigns the correct skeleton template for each beat type
- Dispatches 5 ControlNet calls **in parallel**

**Skeleton templates (pre-designed by you):**
- `encounter.png` — character arriving at a new place
- `obstacle.png` — character facing a large blocking figure
- `choice.png` — character at a crossroads / fork
- `consequence.png` — two characters interacting emotionally
- `resolution.png` — character in peaceful open environment

These templates give structural consistency. ControlNet respects them. Composition is always child-readable.

---

#### Agent 3 — Narrative Writer
**Triggered by:** Each child input during a session (real-time)
**Model:** Llama 3.1 8B via Groq

**Input:**
- Full session blueprint (from Story Architect)
- All previous beat paragraphs (story so far)
- Child's current input
- World state (characters/places from past sessions)
- Age group (controls vocabulary and length)

**Output:** One story paragraph (80–120 words), coherent with everything before it

**At Beat 3:** Called twice in parallel — generates both consequence paragraphs
before the child decides. Correct one served instantly when child chooses.

**At Beat 5:** Receives child's raw ending text → polishes it into a final paragraph
without changing the child's ideas.

---

#### Agent 4 — Safety Guardian
**Triggered by:** Every output before it reaches the child
**Model:** Rule-based + CLIP classifier (NO LLM needed)

**For text:** Keyword list + semantic checks for violence, fear, adult themes, dark content
**For images:** CLIP classifier scoring image against "child-safe" label

**Output:** `{ approved: true }` or `{ approved: false, reason: "..." }`

If rejected → signals Orchestrator → Orchestrator retries the responsible agent
with stricter constraints. Retry is invisible to the child.

---

#### Agent 5 — Child Adapter
**Triggered by:** Each child input
**Model:** Heuristic-based (can add Llama 3.1 later if needed)

**Measures:**
- Word count per input
- Sentence complexity (punctuation, conjunctions)
- Vocabulary richness (unique words / total words)
- Engagement signal (very short = disengaged, detailed = highly engaged)

**Output:** Adaptation signal fed back to Orchestrator
- `simplify_next_prompt` → next beat prompt becomes more guided, simpler options
- `increase_freedom` → next beat prompt is more open-ended
- `maintain` → no change

Over multiple sessions: builds a child profile. Child who writes long imaginative
answers gets more open-ended prompts. Child who gives one-word answers gets
simpler, more scaffolded prompts.

---

#### Agent 6 — Memory Keeper
**Triggered by:** Session start (retrieve) and session end (update)
**Model:** NO LLM — pure database operations

**Stores per child:**
```json
{
  "child_id": "uuid",
  "world_state": {
    "characters_met": [
      { "name": "Kael", "species": "dragon", "trait": "shy", "session": 1 }
    ],
    "places_visited": ["glowing forest", "floating market"],
    "unresolved_threads": ["the locked box was never opened"],
    "moral_choices": [
      { "session": 1, "beat3_choice": "helped", "value": "friendship" },
      { "session": 2, "beat3_choice": "walked_away", "value": "courage" }
    ],
    "avg_input_complexity": 0.62,
    "preferred_themes": ["Discovery", "Courage"]
  }
}
```

Narrative Writer receives this at session start. Characters from session 1 can
reappear in session 5. The world remembers the child.

---

## 5. Technology Stack Decisions

### LLM (all text agents)
**Groq API → Llama 3.1 8B**

| Property | Value |
|---|---|
| Cost | Free (30 req/min, 14,400 req/day) |
| Speed | 500–800 tokens/sec |
| Model | Meta's open-source Llama 3.1 |
| JSON mode | Yes — required for agent structured output |
| Why not OpenAI/Anthropic | Paid, and creates "wrapper" perception |
| Why this is legitimate | Llama is open-source. Groq is compute, not intelligence |

Paid tier if needed: $0.05/million tokens → 1,000 full sessions ≈ $0.10

### Image Generation
**Your fine-tuned ControlNet SDXL → HuggingFace Spaces**

- Your model, your fine-tuning, your endpoint
- Free T4 GPU on HF Spaces
- Upgrade to HF Pro ($9/month) if queue becomes a problem
- Alternative: Replicate API (~$0.004/image, serverless, scales automatically)

### Offline / Demo Fallback
**Ollama + Phi-3 Mini (3.8B Q4) — runs locally**

- Install: `ollama pull phi3:mini`
- ~15 tokens/sec on CPU — acceptable for offline demo
- Pre-generate session images before the demo if running offline

### Orchestration Framework
**LangGraph (Python)**

- Defines agents as graph nodes
- Built-in state management across beats
- Supports parallel node execution (critical for Beat 4 pre-generation)
- Produces visual graph diagram — use in presentation
- Runs as a Python FastAPI microservice alongside the existing NestJS backend

### Database
- **Current:** SQLite — works for development, NOT for concurrent production use
- **For production:** PostgreSQL — handles concurrent writes from multiple sessions
- Migration needed before any multi-user testing

---

## 6. Infrastructure & Where Things Run

```
Your Machine (Backend Server)
│
├── NestJS (existing)
│     mobile API, database, auth, business logic
│
├── Python FastAPI (new microservice)
│     LangGraph Orchestrator
│     All 6 agents (as LangGraph nodes)
│     Communicates with NestJS via internal HTTP
│
└── Ollama (optional, offline fallback)
      phi3:mini model

Free Cloud Services
├── Groq API
│     All LLM inference (Story Architect, Narrative Writer, Scene Director, Child Adapter)
│     Free tier: 30 req/min
│
└── HuggingFace Spaces
      Your fine-tuned ControlNet SDXL
      Receives image prompts from Scene Director
      Returns generated scene images
```

**Rule:** Agents live on your machine. Only inference goes to the cloud.

---

## 7. Full Session Workflow

### Phase 0 — Background Pre-generation (when parent saves config)

```
Parent saves config { theme, value, species[], age, character_count }
  │
  ▼
Orchestrator receives config_saved event
  │
  ├─→ Story Architect Agent
  │     generates session blueprint + 5 image prompts
  │     returns: character, beats, dilemma, choices, image prompts
  │
  ├─→ Scene Director Agent (receives image prompts)
  │     enriches prompts, assigns skeleton templates
  │     dispatches 5 ControlNet calls IN PARALLEL
  │     │
  │     ├─→ Image 1 generated
  │     ├─→ Image 2 generated
  │     ├─→ Image 3 generated
  │     ├─→ Image 4 generated
  │     └─→ Image 5 generated
  │
  ├─→ Safety Guardian (reviews all 5 images)
  │     approved / retry with stricter prompts
  │
  └─→ Session stored as READY in database
        child_id, session_blueprint, 5 images, moral_dilemma, beat1_choices
```

Child never waits for image generation. It all happens before they open the app.

---

### Phase 1 — Child Opens Session

```
Child opens activity
  │
  ▼
Orchestrator
  ├─→ Memory Keeper: retrieve world state for child_id
  │     returns: past characters, unresolved threads, moral history
  │
  └─→ Load session blueprint + images from DB
        show Beat 1 image + opening paragraph + 3 choices
```

---

### Phase 2 — Beat Loop (Beats 1–3)

```
Child submits input for Beat N
  │
  ▼
Orchestrator

  [IN PARALLEL]
  ├─→ Narrative Writer
  │     input: blueprint + story_so_far + child_input + world_state + age
  │     output: Beat N paragraph
  │
  └─→ Child Adapter
        input: child's text
        output: adaptation signal

  Narrative Writer returns paragraph
  │
  ├─→ Safety Guardian (reviews paragraph)
  │     approved → continue
  │     rejected → Orchestrator retries Narrative Writer with stricter constraints
  │
  └─→ paragraph displayed to child
        adaptation signal stored → affects Beat N+1 prompt
```

---

### Phase 3 — Beat 3 Special (Moral Choice)

```
Child reaches Beat 3
  │
  ▼
Orchestrator displays moral dilemma (already in session blueprint)

  [IN PARALLEL — before child decides]
  ├─→ Narrative Writer: "helped" consequence paragraph
  └─→ Narrative Writer: "didn't help" consequence paragraph

Both paragraphs ready and cached.

Child makes choice
  │
  ├─→ Correct paragraph served INSTANTLY (already cached)
  ├─→ Moral choice stored in DB → parent dashboard
  └─→ Memory Keeper queues update: { session, beat3_choice, value }
```

---

### Phase 4 — Beat 5 (Child Ending)

```
Child writes ending in free text
  │
  ▼
Narrative Writer
  input: child's raw ending text + full story_so_far
  task: polish the child's ideas into a final paragraph
        preserve their ideas, improve language, maintain story coherence
  output: final paragraph in the child's voice, elevated
```

---

### Phase 5 — Session Completion

```
All 5 beats complete
  │
  ▼
Orchestrator
  ├─→ Assemble story: beat paragraphs + scene images
  ├─→ Store complete story in DB (child's library)
  ├─→ Update parent dashboard with moral choice
  └─→ Memory Keeper: update world state
        new characters, places, unresolved threads, moral choice, input complexity score
```

---

## 8. Scalability Analysis

### 10–20 Simultaneous Kids (Project / Pilot Scale)

| Component | Handles 20 users? | Notes |
|---|---|---|
| Groq free tier | Yes | 30 req/min; kids don't all submit at the exact same second |
| HF Spaces (image gen) | Maybe slow | Images pre-generated; only issue if 20 parents configure simultaneously |
| LangGraph FastAPI | Yes | Async, each session is independent state |
| NestJS backend | Yes | Designed for concurrent requests |
| SQLite | Risk | Concurrent writes can lock; migrate to PostgreSQL |

### Fix Before Multi-User Testing
1. **SQLite → PostgreSQL** (one-time migration, no cost change)
2. **HF Spaces → HF Pro** ($9/month) or **Replicate** ($0.004/image) if image queue builds

### Production Scale (100–500 kids)
- Groq paid tier: $0.05/million tokens (negligible cost)
- Replicate or Modal for image generation (serverless, auto-scales)
- PostgreSQL with connection pooling
- Deploy Python FastAPI + NestJS to a small VPS (DigitalOcean $12/month droplet)

### The Architecture is Already Production-Ready in Design
- Pre-generation decouples slow work (images) from real-time work (text)
- Agents are stateless — 20 sessions run completely independently
- Orchestrator is async — 20 concurrent graph instances run in parallel
- Heavy inference already offloaded to cloud services

---

## 9. Child Psychology Principles

### Felt Authorship
The single most powerful engagement principle for ages 5–12 is the sense that
"I made this." Every design decision must serve this. A child who sees their
character's name, their chosen place, and the consequence of their moral decision
in a finished story will want to do it again immediately.

### Micro-Feedback Loops
Each beat gives immediate, positive feedback before asking for the next input.
The child sees the result of their choice as a story paragraph within 2 seconds.
Never make a child wait more than 3 seconds for a response.

### No Correct Answer at the Moral Beat
Both paths of Beat 3 lead to a positive, satisfying resolution. The child is
never told they chose "wrong." The parent sees the choice; the app never judges.
This is essential for psychological safety and repeat engagement.

### Age Adaptation

| Age | Input mode | Beat count | Paragraph length | Prompt style |
|---|---|---|---|---|
| 5–6 | Tap choice only | 3 beats | 40 words | Simple, guided |
| 7–8 | Short sentence | 4 beats | 70 words | Semi-open |
| 9–10 | Paragraph | 5 beats | 100 words | Open-ended |
| 11–12 | Free write | 6 beats | 130 words | Co-author mode |

### Avoiding Boredom
- No session looks the same: different images, different character names, different Beat 1 choices
- World memory creates continuity: past characters reappear
- Unpredictability: occasional surprise — a character from a past session shows up
- Short bursts: each paragraph is 40–120 words; no long reading blocks

---

## 10. What Makes This Impressive

### For a Final Year Project

**What you built:**
1. Fine-tuned a ControlNet SDXL model (your dataset, your training)
2. Designed a child-safe prompt schema for image generation
3. Built a multi-agent orchestration system using LangGraph
4. Designed 6 specialized agents each with specific roles and structured output
5. Designed a 5-beat narrative architecture with moral branching
6. Built a world-state persistence system across sessions
7. Built an age-adaptive interaction layer
8. Built a parent moral-choice dashboard

**When someone asks "isn't this just Stable Diffusion + Llama?":**
> "Llama and Stable Diffusion are components, like React is a component.
> The system — the beat structure, the value integration, the pre-generation pipeline,
> the moral branching, the age adaptation, the world memory — that's what I designed
> and built. The model executes my architecture."

### The Presentation Sentence
> "This is not a story generator. It is a system that teaches children how to think
> about values through the stories they co-author."

### What to Show in the Demo
1. Show a parent configuring a session
2. Show the images pre-generating in the background
3. Show a child making choices beat by beat
4. Show the story assembling in real time
5. Show the parent dashboard with the moral choice recorded
6. Show the LangGraph agent graph diagram
7. Show two sessions with the same config → completely different stories

---

## 11. Implementation Roadmap

### Phase 1 — Foundation
- [ ] Set up Python FastAPI microservice alongside NestJS
- [ ] Install LangGraph, define the agent graph skeleton
- [ ] Set up Groq API key, test Llama 3.1 8B JSON mode
- [ ] Deploy ControlNet model to HuggingFace Spaces
- [ ] Migrate database from SQLite to PostgreSQL
- [ ] Design and test the 8–12 skeleton template images for ControlNet

### Phase 2 — Agents
- [ ] Implement Story Architect agent + system prompt
- [ ] Implement Scene Director agent + parallel ControlNet dispatch
- [ ] Implement Safety Guardian (keyword list + CLIP classifier)
- [ ] Implement Narrative Writer agent + system prompt
- [ ] Implement Child Adapter (heuristic-based, no LLM)
- [ ] Implement Memory Keeper (DB read/write, no LLM)
- [ ] Implement Orchestrator routing logic

### Phase 3 — Session Flow
- [ ] Wire parent config → Orchestrator → background pre-generation
- [ ] Wire child beat input → Orchestrator → Narrative Writer → child
- [ ] Implement Beat 3 parallel pre-generation of both consequence paragraphs
- [ ] Implement Beat 5 polishing (child ending → AI elevation)
- [ ] Implement story assembly and storage

### Phase 4 — Child App (Flutter)
- [ ] Replace existing `active_scene_screen.dart` flow with beat-by-beat interaction
- [ ] Remove polling mechanism (story is built live, no polling needed)
- [ ] Add moral choice UI for Beat 3
- [ ] Add free-text ending input for Beat 5
- [ ] Update story display screen for beat-by-beat assembly

### Phase 5 — Parent App (Flutter)
- [ ] Add moral choice display to parent dashboard
- [ ] Show session history with choice timeline
- [ ] Remove scene-set selection (no longer needed)

### Phase 6 — Polish
- [ ] Test with age 7–8 target group
- [ ] Tune Narrative Writer system prompt for vocabulary level
- [ ] Tune Safety Guardian thresholds
- [ ] Add offline fallback (Ollama + pre-generated images for demo)
- [ ] Export LangGraph agent graph diagram for presentation

---

## Key Files to Know (Current Codebase)

| File | Purpose |
|---|---|
| `ai_services/storyteller_ai/src/story/story.service.ts` | Current story generation — will be replaced |
| `ai_services/storyteller_ai/src/scene/scene.service.ts` | Scene selection — will be replaced with generation |
| `ai_services/storyteller_ai/src/reflection/reflection.service.ts` | Reflection trigger — architecture changes completely |
| `ai_services/storyteller_ai/src/config/config.service.ts` | Parent config — mostly preserved |
| `ai_services/storyteller_ai/src/ai/ai.service.ts` | Current Mistral call — replaced by LangGraph agents |
| `project/lib/features/story/screens/active_scene_screen.dart` | Child scene view — major UI changes needed |
| `project/lib/features/story/screens/generated_story_screen.dart` | Polling screen — removed, replaced by live beat flow |
| `project_parent1/lib/screens/daily_config_screen.dart` | Parent config — add moral choice history display |

---

*Document created: 2026-04-25*
*Based on design discussions before implementation began.*
*Update this document when architectural decisions change.*
