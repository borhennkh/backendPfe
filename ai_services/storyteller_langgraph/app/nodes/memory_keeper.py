import logging
from app.state import BeatState
from app.utils.groq_client import chat

logger = logging.getLogger(__name__)


def memory_keeper_node(state: BeatState) -> dict:
    beat_number = state["beat_plan"]["beat_number"]
    beat_type   = state["beat_plan"]["beat_type"]
    logger.info(f"MemoryKeeper: updating world state after beat {beat_number}")

    system = (
        "You are a story memory manager. Update the accumulated story context after each beat.\n"
        "Keep plot_so_far concise (2-3 sentences max). Extract moral lessons demonstrated so far.\n"
        "Always respond with valid JSON."
    )

    user = (
        f"Update story context after beat {beat_number} ({beat_type}).\n\n"
        f"What happened: \"{state['narrative_text'][:300]}\"\n"
        f"Child chose: \"(branch pre-generation — no choice yet)\"\n"
        f"Previous plot summary: \"{state['plot_so_far'] or 'none'}\"\n"
        f"Previous moral lessons: {state['moral_lessons']}\n"
        f"Value being taught: {state['value_focus']}\n\n"
        "Return JSON:\n"
        "{\n"
        '  "plot_so_far": "updated 2-3 sentence plot summary including this beat",\n'
        '  "moral_lessons": ["list of moral lessons demonstrated so far (max 3, build on previous list)"]\n'
        "}"
    )

    result = chat(system, user, json_mode=True)

    return {
        "plot_so_far_after":   result.get("plot_so_far", state["plot_so_far"]),
        "moral_lessons_after": result.get("moral_lessons", state["moral_lessons"]),
        "child_choices_after": state["child_choices"],  # choices not updated here — NestJS owns that
    }
