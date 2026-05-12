import logging
from app.state import BeatState
from app.utils.groq_client import chat

logger = logging.getLogger(__name__)

AGE_GUIDELINES = {
    "4-6":   "Sentences: 5–8 words max. Vocabulary: 1–2 syllable words only. Concepts: very concrete and literal. No abstract ideas.",
    "7-9":   "Sentences: up to 12 words. Vocabulary: clear everyday language. Concepts: simple cause-and-effect, mild moral dilemmas okay.",
    "10-12": "Sentences: compound sentences fine. Vocabulary: normal range. Concepts: nuanced emotions and moral complexity are welcome.",
}

WORD_COUNTS = {
    "4-6":   "40–60 words total. Max 2 short paragraphs. Each paragraph: 2–3 sentences.",
    "7-9":   "80–120 words total. 2–3 paragraphs. Each paragraph: 2–4 sentences.",
    "10-12": "120–180 words total. 3 paragraphs. Each paragraph: 3–5 sentences.",
}

BEAT_STYLE = {
    "encounter":   "Set the world and introduce the character with a sense of WONDER and curiosity. The child should feel excited to explore. End with something unexpected that makes them want to know more.",
    "obstacle":    "Build MILD TENSION — something is in the way, but it is not scary. Show the character's feelings (confusion, determination, worry) through action and dialogue, not just description.",
    "choice":      "Present the dilemma CLEARLY and FAIRLY — both paths must sound equally appealing. Never hint at a 'correct' answer. The child must feel the weight of the decision.",
    "consequence": "Open the FIRST sentence by directly showing the result of the child's last choice — make it obvious their decision mattered. Then show how the world reacts.",
    "resolution":  "Warm, CELEBRATORY, and satisfying. Tie back to the moral value naturally — show it in action, not as a lecture. Leave the child feeling proud of their journey.",
}


def narrative_writer_node(state: BeatState) -> dict:
    beat_plan   = state["beat_plan"]
    characters  = state["characters"]
    strict_mode = state.get("strict_mode", False)

    logger.info(f"NarrativeWriter: beat {beat_plan['beat_number']} ({beat_plan['beat_type']}) strict={strict_mode}")

    char_summary = ", ".join(f"{c['name']} the {c['species']} ({c['role']})" for c in characters)
    age_guideline = AGE_GUIDELINES.get(state["age_group"], AGE_GUIDELINES["7-9"])
    word_count    = WORD_COUNTS.get(state["age_group"], WORD_COUNTS["7-9"])
    beat_style    = BEAT_STYLE.get(beat_plan["beat_type"], "")

    safety_note = (
        "\nIMPORTANT: Previous output was flagged unsafe. Be extra careful — "
        "no dark imagery, no fear, no conflict that could distress a child. Warm and gentle only."
        if strict_mode else ""
    )

    system = (
        f"You are a children's story writer crafting a personalised, interactive picture-book "
        f"for a {state['age_group']}-year-old.\n"
        f"Age writing rules: {age_guideline}\n"
        f"Length rules: {word_count} Never exceed the word limit — a shorter, punchy story holds children's attention better than a long one.\n"
        f"Dialogue rule: every beat MUST include at least one line of spoken dialogue from a character. "
        f"Dialogue brings characters to life and is the single most engaging element for children. "
        f"Use single quotes: 'Let us go!' not \"Let us go!\"\n"
        f"Safety: no violence, fear, scary imagery, or adult themes. Keep the tone warm, engaging, and age-appropriate.{safety_note}\n"
        "Always respond with valid JSON. CRITICAL: never use double-quotes inside a JSON string value "
        "— use single quotes for all dialogue."
    )

    if state.get("child_choices"):
        choice_directive = (
            "══ CHILD'S CHOICES — HIGHEST PRIORITY ══\n"
            "The child made the following decisions. These are NON-NEGOTIABLE. "
            "The story content MUST directly follow from them.\n"
            + "\n".join(f"  ▶ {c}" for c in state["child_choices"])
            + "\n\nRULE: If ANY part of the beat-tone guide below would contradict these choices, "
            "IGNORE that part of the guide and write what the child's decision actually leads to instead.\n"
            "If the child chose NOT to do something, the story must clearly show they did NOT do it.\n"
            "══════════════════════════════════════════"
        )
    else:
        choice_directive = "This is the opening beat — no prior choices yet. Introduce the world and characters."

    is_resolution = beat_plan["beat_type"] == "resolution"
    writing_task = (
        f"Write a satisfying conclusion that honours all the choices the child made. "
        f"LENGTH: {word_count} No further choice needed."
        if is_resolution else
        f"Write the narrative, then a choice question and exactly 2 distinct options that lead to genuinely different outcomes. "
        f"LENGTH: {word_count}"
    )

    user = (
        f"{choice_directive}\n\n"
        f"Write beat {beat_plan['beat_number']}/5 ({beat_plan['beat_type']}).\n\n"
        f"CHARACTERS: {char_summary}\n"
        f"SETTING: {state['setting']}\n"
        f"STORY SO FAR: {state['plot_so_far'] or 'The story is just beginning.'}\n"
        f"EMOTIONAL TONE FOR THIS BEAT: {beat_plan['emotional_tone']}\n"
        f"BEAT STYLE GUIDE: {beat_style}\n"
        f"VALUE TO REINFORCE: {state['value_focus'] or 'kindness and courage'}\n"
        f"AGE GROUP: {state['age_group']} years\n\n"
        f"WRITING TASK\n{writing_task}\n\n"
        'Return ONLY this JSON with exactly 3 keys:\n'
        '{\n'
        '  "narrative_text": "all paragraphs as ONE string with \\n\\n between them",\n'
        '  "choice_prompt": "a short direct question to the child e.g. \'What does Zara do next?\'",\n'
        '  "choice_options": ["I\'ll...", "I want to..."]\n'
        '}\n\n'
        'RULES:\n'
        '- narrative_text is a single flat string — never split into separate JSON keys\n'
        '- narrative_text MUST contain at least one line of spoken dialogue using single quotes, e.g. \'Come with me!\' said Zara.\n'
        '- Single quotes for ALL dialogue inside narrative_text — never double quotes\n'
        '- choice_prompt must be a plain question addressed to the child — NO author notes, NO meta-commentary, NO parenthetical instructions, NO references to "the writer" or "the story"\n'
        '- choice_options MUST be written in first person from the child\'s point of view, starting with "I\'ll", "I want to", "I decide to", or similar — the child speaks as the character. Example: "I\'ll stop and help the little fox!" not "Help the little fox"\n'
        '- choice_options must be [] ONLY for beat 5 (resolution). All other beats MUST have exactly 2 options.\n'
        '- Exactly 3 top-level JSON keys, nothing else'
    )

    result = chat(system, user, json_mode=True)

    # Safety net: non-resolution beats must have 2 options
    options = result.get("choice_options", [])
    if not is_resolution and len(options) < 2:
        logger.warning(f"Beat {beat_plan['beat_number']} returned {len(options)} options — will retry via safety node")

    return {
        "narrative_text":  result.get("narrative_text", ""),
        "choice_prompt":   result.get("choice_prompt", ""),
        "choice_options":  options,
        "retry_count":     state.get("retry_count", 0),
        "strict_mode":     strict_mode,
    }
