import logging
from app.state import BeatState
from app.utils.image_client import generate_image, load_template
from app.utils.groq_client import caption_sketch

logger = logging.getLogger(__name__)


_STYLE_MODIFIERS = {
    "watercolor": "watercolor painting, soft brush strokes, paper texture, gentle wash colors, ",
    "anime":      "anime style, cel shading, bold outlines, expressive eyes, studio ghibli inspired, ",
    "cartoon":    "cartoon illustration, bold black outlines, flat saturated colors, ",
    "realistic":  "semi-realistic digital painting, detailed lighting, textured surfaces, ",
}

# Per-style ControlNet conditioning weight: tighter for line-art styles that
# benefit from preserving the child's sketch; looser for painterly styles that
# need room to reinterpret the lines as brush strokes / fur / lighting.
_STYLE_CONTROLNET_SCALE = {
    "watercolor": 0.6,
    "anime":      1.0,
    "cartoon":    1.0,
    "realistic":  0.5,
}


def _style_modifier(style: str) -> str:
    return _STYLE_MODIFIERS.get(style, _STYLE_MODIFIERS["cartoon"])


def _style_controlnet_scale(style: str) -> float:
    return _STYLE_CONTROLNET_SCALE.get(style, 0.9)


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
    style: str = "cartoon",
) -> dict:
    """Generate an AI image from a child's sketch (sketch = ControlNet conditioning image)."""
    if task_description:
        prompt = _build_drawing_prompt(task_description, characters, setting, style)
    else:
        caption = caption_sketch(sketch_b64)
        prompt  = _build_free_drawing_prompt(caption, style)

    image_b64 = generate_image(prompt, sketch_b64, controlnet_scale=_style_controlnet_scale(style))
    return {
        "generated_image_b64": image_b64,
        "image_status": "ready" if image_b64 else "failed",
    }


def _build_free_drawing_prompt(caption: str, style: str = "cartoon") -> str:
    content = caption if caption else "colorful characters and shapes"
    return (
        f"{_style_modifier(style)}"
        "masterpiece, best quality, highly detailed, children's book digital illustration, "
        "vibrant colors, soft warm lighting, cute expressive characters, magical atmosphere, "
        f"sharp focus, professional art, {content}, "
        "colorful, playful, safe for children, 2D flat art style"
    )


def _build_drawing_prompt(task_description: str, characters: list, setting: str, style: str = "cartoon") -> str:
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
        f"{_style_modifier(style)}"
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
