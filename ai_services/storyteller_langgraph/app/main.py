import logging
import os
import threading
from contextlib import asynccontextmanager

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from typing import List

# Colab's T4 GPU can only handle one inference at a time.
# This lock queues concurrent /generate-*-image requests instead of crashing.
_gpu_lock = threading.Lock()

from app.graph import text_graph, beat_graph
from app.nodes.story_architect import create_blueprint
from app.nodes.scene_director import generate_scene_image, generate_drawing_image

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(name)s  %(message)s")
logger = logging.getLogger(__name__)


# ── Request / response models ─────────────────────────────────────────────────

class BlueprintRequest(BaseModel):
    theme:            str
    selected_species: List[str]
    character_count:  int
    value_focus:      str
    age_group:        str


class BeatPlanInput(BaseModel):
    beat_number:    int
    beat_type:      str
    emotional_tone: str
    summary:        str = ""


class BeatRequest(BaseModel):
    beat_plan:     BeatPlanInput
    characters:    List[dict]
    setting:       str
    plot_so_far:   str       = ""
    child_choices: List[str] = []
    moral_lessons: List[str] = []
    value_focus:   str       = ""
    age_group:     str       = "7-9"


class BeatImageRequest(BaseModel):
    characters:     List[dict]
    setting:        str
    narrative_text: str
    beat_type:      str
    emotional_tone: str


class DrawingImageRequest(BaseModel):
    sketch_b64:       str
    task_description: str = ""
    characters:       List[dict] = []
    setting:          str = ""
    style:            str = "cartoon"


# ── App ───────────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Storyteller LangGraph service starting up...")
    logger.info("Text graph and beat graph compiled and ready.")
    yield
    logger.info("Storyteller LangGraph service shutting down.")


app = FastAPI(
    title="Storyteller LangGraph Service",
    description="Multi-agent story generation pipeline using LangGraph for the 1pfe storyteller feature.",
    version="2.0.0",
    lifespan=lifespan,
)


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "service": "storyteller-langgraph"}


@app.post("/generate-blueprint")
def generate_blueprint_endpoint(body: BlueprintRequest):
    """Story Architect: generate the 5-beat blueprint for a new session."""
    logger.info(f"POST /generate-blueprint — theme={body.theme}")
    try:
        blueprint = create_blueprint(body.model_dump())
        return blueprint
    except Exception as exc:
        logger.error(f"Blueprint generation failed: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/generate-beat")
def generate_beat_endpoint(body: BeatRequest):
    """
    Text-only beat pipeline (fast ~15s):
      NarrativeWriter → SafetyGuardian → (retry loop) → MemoryKeeper

    Returns narrative, choices, plot_so_far_after, moral_lessons_after.
    image_status is set to "generating" — NestJS fires /generate-beat-image separately.
    """
    logger.info(f"POST /generate-beat — beat={body.beat_plan.beat_number} type={body.beat_plan.beat_type}")

    initial_state = {
        "beat_plan":        body.beat_plan.model_dump(),
        "characters":       body.characters,
        "setting":          body.setting,
        "plot_so_far":      body.plot_so_far,
        "child_choices":    body.child_choices,
        "moral_lessons":    body.moral_lessons,
        "value_focus":      body.value_focus,
        "age_group":        body.age_group,
        # Intermediate fields
        "narrative_text":  "",
        "choice_prompt":   "",
        "choice_options":  [],
        "safety_approved": True,
        "safety_issues":   [],
        "retry_count":     0,
        "strict_mode":     False,
        "image_prompt":    "",
        # Output fields — image not generated here
        "scene_image_b64":      "",
        "plot_so_far_after":    "",
        "moral_lessons_after":  [],
        "child_choices_after":  [],
        "image_status":         "generating",
    }

    try:
        final_state = text_graph.invoke(initial_state)
    except Exception as exc:
        logger.error(f"Beat text generation failed: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))

    return {
        "beat_number":   body.beat_plan.beat_number,
        "beat_type":     body.beat_plan.beat_type,
        "narrative_text":  final_state["narrative_text"],
        "choice_prompt":   final_state["choice_prompt"],
        "choice_options":  final_state["choice_options"],
        "scene_image_b64": "",
        "image_prompt":    "",
        "image_status":    "generating",
        "plot_so_far_after":   final_state["plot_so_far_after"],
        "moral_lessons_after": final_state["moral_lessons_after"],
        "child_choices_after": final_state["child_choices_after"],
    }


@app.post("/generate-beat-image")
def generate_beat_image_endpoint(body: BeatImageRequest):
    """
    Slow image-only pipeline (~2-3 min, runs in background via NestJS fire-and-forget).
    Called after /generate-beat has already saved the beat with image_status="generating".
    Returns {scene_image_b64, image_prompt, image_status} so NestJS can patch the beat.
    """
    logger.info(f"POST /generate-beat-image — beat_type={body.beat_type}")
    try:
        with _gpu_lock:
            result = generate_scene_image(
                characters=body.characters,
                setting=body.setting,
                narrative_text=body.narrative_text,
                beat_type=body.beat_type,
                emotional_tone=body.emotional_tone,
            )
        return result
    except Exception as exc:
        logger.error(f"Beat image generation failed: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/generate-drawing-image")
def generate_drawing_image_endpoint(body: DrawingImageRequest):
    """
    Generate an AI image from a child's hand-drawn sketch.
    The sketch is used as the ControlNet conditioning image (replaces the beat template).
    Returns {generated_image_b64, image_status}.
    """
    logger.info(f"POST /generate-drawing-image style={body.style} task={body.task_description[:60]}")
    try:
        with _gpu_lock:
            result = generate_drawing_image(
                sketch_b64=body.sketch_b64,
                task_description=body.task_description,
                characters=body.characters,
                setting=body.setting,
                style=body.style,
            )
        return result
    except Exception as exc:
        logger.error(f"Drawing image generation failed: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/graph-diagram", response_class=Response)
def graph_diagram():
    """Returns the LangGraph text pipeline as a PNG image."""
    try:
        png_bytes = text_graph.get_graph().draw_mermaid_png()
        return Response(content=png_bytes, media_type="image/png")
    except Exception as exc:
        logger.error(f"Graph diagram generation failed: {exc}")
        raise HTTPException(status_code=500, detail=f"Diagram generation failed: {exc}")
