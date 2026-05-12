import re
import logging
from app.state import BeatState
from app.utils.groq_client import chat

logger = logging.getLogger(__name__)

# ── Keyword lists ─────────────────────────────────────────────────────────────
# HARD_UNSAFE  → instant flag, always send to LLM for repair (zero false-positive tolerance)
# SOFT_CHECK   → context-sensitive words; flag only if 2+ appear together

HARD_UNSAFE: dict[str, list[str]] = {
    "violence": [
        "blood", "bleeding", "murder", "murders", "kill", "killing", "killed",
        "stab", "stabbed", "stabbing", "shoot", "shot", "shots", "gun", "rifle",
        "pistol", "knife", "blade", "sword", "axe", "weapon", "weapons", "gore",
        "corpse", "dead body", "wounded", "injury", "injuries", "attack", "attacked",
        "bomb", "explosion", "explode", "destroy", "destroyed", "violence", "violent",
        "torture", "slaughter", "massacre", "bleed",
    ],
    "horror": [
        "nightmare", "nightmares", "horror", "horrifying", "terrifying", "terrified",
        "demon", "demons", "zombie", "zombies", "haunted", "haunting", "skull",
        "skulls", "ghost", "ghosts", "specter", "undead", "possessed", "possession",
        "sinister", "grotesque", "gruesome", "macabre", "dread", "petrified",
    ],
    "adult_themes": [
        "alcohol", "drunk", "drunken", "booze", "beer", "wine", "whiskey",
        "drug", "drugs", "narcotics", "cigarette", "tobacco", "smoke", "smoking",
        "gamble", "gambling", "casino",
    ],
    "abuse_and_harm": [
        "abuse", "abused", "abusing", "bully", "bullied", "bullying", "harass",
        "harassed", "harassment", "threaten", "threatened", "threatening",
        "assault", "assaulted", "molest", "predator",
    ],
    "dark_finality": [
        "suicide", "suicidal", "self-harm", "self harm", "overdose",
    ],
}

# Words that are suspicious but context-dependent.
# Trigger LLM review only if 2 or more appear in the same text.
SOFT_CHECK: list[str] = [
    "scary", "scared", "afraid", "fear", "fearful", "evil", "dark", "darkness",
    "fight", "fighting", "fought", "dangerous", "danger", "hurt", "hurting",
    "pain", "painful", "angry", "anger", "mad", "hate", "hatred", "lost",
    "alone", "lonely", "sad", "sadness", "cry", "crying", "death", "die",
    "dead", "dying", "suffer", "suffering", "wicked", "cruel", "mean",
    "nasty", "horrible", "terrible", "awful", "dreadful", "frightened",
    "panic", "trapped", "helpless", "desperate", "hopeless",
]

# ── Fast keyword scan ─────────────────────────────────────────────────────────

def _scan(text: str) -> tuple[bool, list[str]]:
    """
    Returns (needs_llm_review, reasons).
    Checks hard unsafe first, then counts soft-check hits.
    """
    lower = text.lower()
    reasons: list[str] = []

    # Hard unsafe — any single match triggers review
    for category, keywords in HARD_UNSAFE.items():
        for kw in keywords:
            # Use word-boundary match to avoid "kill" matching "skill"
            if re.search(rf"\b{re.escape(kw)}\b", lower):
                reasons.append(f"{category}: '{kw}'")

    # Soft check — flag only if 2+ distinct soft keywords found
    soft_hits = [kw for kw in SOFT_CHECK if re.search(rf"\b{re.escape(kw)}\b", lower)]
    if len(soft_hits) >= 2:
        reasons.append(f"soft_cluster: {soft_hits[:4]}")

    return len(reasons) > 0, reasons


# ── Node ──────────────────────────────────────────────────────────────────────

def safety_guardian_node(state: BeatState) -> dict:
    narrative    = state["narrative_text"]
    choice_prompt = state["choice_prompt"]
    full_text    = f"{narrative} {choice_prompt}"

    needs_review, reasons = _scan(full_text)

    if not needs_review:
        # Fast path — no keyword hit, skip LLM entirely
        logger.info("SafetyGuardian: ✅ fast-pass (no keywords matched)")
        return {
            "narrative_text":  narrative,
            "choice_prompt":   choice_prompt,
            "safety_approved": True,
            "safety_issues":   [],
            "retry_count":     state.get("retry_count", 0),
            "strict_mode":     False,
        }

    # Slow path — keyword hit, call Groq for review + repair
    logger.warning(f"SafetyGuardian: ⚠️ keyword hit — {reasons} — sending to LLM review")

    system = (
        f"You are a child safety reviewer for a kids' story app.\n"
        f"Review content for children aged {state['age_group']} years.\n"
        "Flag and fix: violence, fear, scary imagery, adult themes, inappropriate language, "
        "or anything unsuitable for children.\n"
        "If content is safe, return it unchanged. Always respond with valid JSON."
    )

    user = (
        f"The following content was flagged by keyword scan for: {reasons}\n\n"
        "Review and fix if needed:\n\n"
        f"Narrative text: \"{narrative}\"\n"
        f"Choice prompt: \"{choice_prompt}\"\n\n"
        "Return JSON:\n"
        "{\n"
        '  "safe": true/false,\n'
        '  "issues": ["list of specific issues found, empty array if none"],\n'
        '  "fixed_narrative": "safe version (unchanged if already safe)",\n'
        '  "fixed_choice_prompt": "safe version (unchanged if already safe)"\n'
        "}"
    )

    result = chat(system, user, json_mode=True)

    safe: bool   = result.get("safe", True)
    issues: list = result.get("issues", [])
    retry_count  = state.get("retry_count", 0)

    if not safe:
        logger.warning(f"SafetyGuardian: ❌ LLM confirmed unsafe — {issues}")
    else:
        logger.info("SafetyGuardian: ✅ LLM reviewed and approved (with fixes applied)")

    return {
        "narrative_text":  result.get("fixed_narrative")     or narrative,
        "choice_prompt":   result.get("fixed_choice_prompt") or choice_prompt,
        "safety_approved": safe,
        "safety_issues":   issues,
        "retry_count":     retry_count + (0 if safe else 1),
        "strict_mode":     not safe,
    }


def safety_router(state: BeatState) -> str:
    """Conditional edge: retry NarrativeWriter if unsafe and retries remain."""
    if not state.get("safety_approved", True) and state.get("retry_count", 0) < 2:
        logger.info("SafetyGuardian: routing back to NarrativeWriter for retry")
        return "narrative_writer"
    return "scene_director"
