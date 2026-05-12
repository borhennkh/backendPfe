import logging
from app.state import BeatState
from app.utils.image_client import generate_image, load_template

logger = logging.getLogger(__name__)


def scene_director_node(state: BeatState) -> dict:
    beat_type  = state["beat_plan"]["beat_type"]
    characters = state["characters"]
    logger.info(f"SceneDirector: generating scene for beat type '{beat_type}'")

    image_prompt = _build_image_prompt(state)
    control_b64  = load_template(beat_type)
    image_b64    = generate_image(image_prompt, control_b64)

    return {
        "image_prompt":    image_prompt,
        "scene_image_b64": image_b64,
        "image_status":    "ready" if image_b64 else "failed",
    }


def generate_scene_image(
    characters: list,
    setting: str,
    narrative_text: str,
    beat_type: str,
    emotional_tone: str,
) -> dict:
    """
    Standalone call (not a LangGraph node) used by /generate-beat-image.
    Generates just the scene image and returns {scene_image_b64, image_status}.
    """
    state = {
        "characters":    characters,
        "setting":       setting,
        "narrative_text": narrative_text,
        "beat_plan":     {"beat_type": beat_type, "emotional_tone": emotional_tone},
    }
    image_prompt = _build_image_prompt(state)
    control_b64  = load_template(beat_type)
    image_b64    = generate_image(image_prompt, control_b64)
    return {
        "scene_image_b64": image_b64,
        "image_prompt":    image_prompt,
        "image_status":    "ready" if image_b64 else "failed",
    }


def generate_drawing_image(
    sketch_b64: str,
    task_description: str,
    characters: list,
    setting: str,
) -> dict:
    """Generate an AI image from a child's sketch (sketch = ControlNet conditioning image)."""
    prompt = _build_drawing_prompt(task_description, characters, setting)
    image_b64 = generate_image(prompt, sketch_b64)
    return {
        "generated_image_b64": image_b64,
        "image_status": "ready" if image_b64 else "failed",
    }


def _build_drawing_prompt(task_description: str, characters: list, setting: str) -> str:
    char_visuals = []
    for c in characters[:2]:
        name = c.get("name", "")
        if c.get("visual"):
            char_visuals.append(f"{name}: {c['visual']}")
        elif c.get("species"):
            traits = ", ".join(c["traits"][:2]) if c.get("traits") else ""
            char_visuals.append(f"{name}: cute {c['species']}{', ' + traits if traits else ''}")
    char_str = " | ".join(char_visuals)

    return (
        "masterpiece, best quality, highly detailed, children's book digital illustration, "
        "vibrant colors, soft warm lighting, cute expressive characters, magical atmosphere, "
        f"sharp focus, professional art, {setting or 'magical world'}, "
        f"{char_str + '. ' if char_str else ''}"
        f"scene inspired by child drawing: {task_description}"
    )


def _build_image_prompt(state: BeatState) -> str:
    # Template-based prompt — same data as before, no Groq call needed.
    # The LLM was just reformatting data already available in state.
    characters = state["characters"]
    char_visuals = []
    for c in characters:
        if c.get("visual"):
            char_visuals.append(f"{c['name']}: {c['visual']}")
        else:
            traits = (", " + ", ".join(c["traits"][:2])) if c.get("traits") else ""
            char_visuals.append(f"{c['name']}: cute {c['species']}{traits}")
    char_summary = " | ".join(char_visuals)

    mood    = state["beat_plan"]["emotional_tone"]
    snippet = state["narrative_text"][:220].replace("\n", " ").strip()

    return (
        "masterpiece, best quality, highly detailed, children's book digital illustration, "
        "vibrant colors, soft warm lighting, cute expressive characters, magical atmosphere, "
        f"sharp focus, professional art, {state['setting']}, {mood} mood, "
        f"characters: {char_summary}. scene: {snippet}"
    )
