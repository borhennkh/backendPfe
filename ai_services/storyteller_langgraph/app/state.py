from typing import TypedDict, List


class BeatState(TypedDict):
    # ── Inputs (provided by NestJS) ───────────────────────────────────────────
    beat_plan:     dict        # { beat_number, beat_type, emotional_tone, summary }
    characters:    List[dict]  # [{ name, species, role, traits }]
    setting:       str
    plot_so_far:   str
    child_choices: List[str]   # e.g. ["Beat 1: helped the rabbit"]
    moral_lessons: List[str]
    value_focus:   str
    age_group:     str

    # ── Intermediate (written by nodes, read by downstream nodes) ─────────────
    narrative_text:  str
    choice_prompt:   str
    choice_options:  List[str]
    safety_approved: bool
    safety_issues:   List[str]
    retry_count:     int   # incremented on each safety retry; max 2
    strict_mode:     bool  # True after first safety rejection
    image_prompt:    str

    # ── Outputs (returned to NestJS in HTTP response) ─────────────────────────
    scene_image_b64:      str
    plot_so_far_after:    str
    moral_lessons_after:  List[str]
    child_choices_after:  List[str]
    image_status:         str  # "ready" | "failed"
