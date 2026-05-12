import logging
from app.utils.groq_client import chat

logger = logging.getLogger(__name__)

AGE_GUIDELINES = {
    "4-6":   "Sentences: 5–8 words max. Vocabulary: 1–2 syllable words only. Concepts: very concrete and literal. No abstract ideas.",
    "7-9":   "Sentences: up to 12 words. Vocabulary: clear everyday language. Concepts: simple cause-and-effect, mild moral dilemmas okay.",
    "10-12": "Sentences: compound sentences fine. Vocabulary: normal range. Concepts: nuanced emotions and moral complexity are welcome.",
}


def create_blueprint(input: dict) -> dict:
    logger.info(f"StoryArchitect: creating blueprint for theme '{input['theme']}'")

    system = (
        "You are a children's story architect. Design a flexible 5-beat story structure that teaches a moral value.\n"
        "The 5 beats must follow this exact order: encounter, obstacle, choice, consequence, resolution.\n"
        f"CHARACTER COUNT RULE: Generate EXACTLY {input['character_count']} named character(s). No more, no fewer.\n\n"
        "CRITICAL RULE FOR BEAT SUMMARIES:\n"
        "Beat summaries must describe the EMOTIONAL ARC and SITUATION TYPE only — never a specific plot outcome.\n"
        "The child will make choices that determine what actually happens. Your summaries must work regardless of what the child decides.\n"
        "BAD summary: 'Zara helps the rabbit and they become best friends' (prescribes an outcome)\n"
        "GOOD summary: 'A moment of connection or conflict arises, and feelings of uncertainty fill the air' (emotion + situation, outcome-neutral)\n\n"
        "Always respond with valid JSON matching the schema exactly."
    )

    user = (
        f"Create a story blueprint with:\n"
        f"- Theme: {input['theme']}\n"
        f"- Species available: {', '.join(input['selected_species'])}\n"
        f"- Number of characters: {input['character_count']}\n"
        f"- Moral value to teach: {input['value_focus']}\n"
        f"- Target age group: {input['age_group']} years\n\n"
        'Return JSON:\n'
        '{\n'
        '  "title": "story title",\n'
        '  "characters": [\n'
        '    {\n'
        '      "name": "...",\n'
        '      "species": "...",\n'
        '      "role": "protagonist|supporting",\n'
        '      "traits": ["..."],\n'
        '      "visual": "locked physical description used in EVERY scene image — include fur/skin/feather color, eye color, outfit or accessory, one distinguishing feature. Example: small golden-furred rabbit, bright blue eyes, tiny red scarf, fluffy white tail"\n'
        '    }\n'
        '  ],\n'
        '  "setting": "brief setting description",\n'
        '  "moral_arc": "one sentence describing the moral journey",\n'
        '  "beat_plans": [\n'
        '    { "beat_number": 1, "beat_type": "encounter",    "summary": "outcome-neutral", "emotional_tone": "..." },\n'
        '    { "beat_number": 2, "beat_type": "obstacle",     "summary": "outcome-neutral", "emotional_tone": "..." },\n'
        '    { "beat_number": 3, "beat_type": "choice",       "summary": "outcome-neutral", "emotional_tone": "..." },\n'
        '    { "beat_number": 4, "beat_type": "consequence",  "summary": "outcome-neutral", "emotional_tone": "..." },\n'
        '    { "beat_number": 5, "beat_type": "resolution",   "summary": "outcome-neutral", "emotional_tone": "..." }\n'
        '  ]\n'
        '}'
    )

    return chat(system, user, json_mode=True)
