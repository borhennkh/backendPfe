from langgraph.graph import StateGraph, END

from app.state import BeatState
from app.nodes.narrative_writer import narrative_writer_node
from app.nodes.safety_guardian  import safety_guardian_node, safety_router
from app.nodes.scene_director   import scene_director_node
from app.nodes.memory_keeper    import memory_keeper_node


def build_beat_graph() -> StateGraph:
    """
    Full beat pipeline (text + image).
    Kept for reference / one-shot usage; NestJS now calls the split endpoints instead.

    Flow:
        narrative_writer
             │
             ▼
        safety_guardian ──(unsafe, retries < 2)──▶ narrative_writer
             │
             └──(safe or retries exhausted)
                     │
                     ▼
               scene_director
                     │
                     ▼
               memory_keeper
                     │
                     ▼
                    END
    """
    graph = StateGraph(BeatState)
    graph.add_node("narrative_writer", narrative_writer_node)
    graph.add_node("safety_guardian",  safety_guardian_node)
    graph.add_node("scene_director",   scene_director_node)
    graph.add_node("memory_keeper",    memory_keeper_node)
    graph.set_entry_point("narrative_writer")
    graph.add_edge("narrative_writer", "safety_guardian")
    graph.add_edge("scene_director",   "memory_keeper")
    graph.add_edge("memory_keeper",    END)
    graph.add_conditional_edges(
        "safety_guardian",
        safety_router,
        {
            "narrative_writer": "narrative_writer",
            "scene_director":   "scene_director",
        },
    )
    return graph.compile()


def _text_safety_router(state: BeatState) -> str:
    """Same retry logic as safety_router but routes to memory_keeper instead of scene_director."""
    from app.nodes.safety_guardian import safety_router as _orig
    result = _orig(state)
    return "narrative_writer" if result == "narrative_writer" else "memory_keeper"


def build_text_graph() -> StateGraph:
    """
    Text-only pipeline — no image generation.

    Flow:
        narrative_writer
             │
             ▼
        safety_guardian ──(unsafe, retries < 2)──▶ narrative_writer
             │
             └──(safe or retries exhausted)
                     │
                     ▼
               memory_keeper   ← plot_so_far_after + moral_lessons_after ready here
                     │
                     ▼
                    END

    Returns immediately (~15 s). NestJS saves the beat, triggers next-level
    generation, then calls /generate-beat-image asynchronously.
    """
    graph = StateGraph(BeatState)
    graph.add_node("narrative_writer", narrative_writer_node)
    graph.add_node("safety_guardian",  safety_guardian_node)
    graph.add_node("memory_keeper",    memory_keeper_node)
    graph.set_entry_point("narrative_writer")
    graph.add_edge("narrative_writer", "safety_guardian")
    graph.add_edge("memory_keeper",    END)
    graph.add_conditional_edges(
        "safety_guardian",
        _text_safety_router,
        {
            "narrative_writer": "narrative_writer",
            "memory_keeper":    "memory_keeper",
        },
    )
    return graph.compile()


# Module-level compiled graphs — built once on import, reused for every request
beat_graph = build_beat_graph()
text_graph = build_text_graph()
