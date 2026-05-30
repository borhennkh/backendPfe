import os
import re
import time
import json
import logging
import threading
from collections import deque
from groq import Groq
from json_repair import repair_json

logger = logging.getLogger(__name__)

_client: Groq | None = None

# ── Proactive token budget tracker ────────────────────────────────────────────
# Tracks actual token usage in a rolling 60-second window.
# Before every Groq call we check headroom and sleep if needed — this prevents
# 429s entirely instead of waiting to react after they happen.

_TPM_BUDGET  = 14_400        # conservative: 28% below llama-3.1-8b-instant's 20 000 TPM free-tier limit
_token_log: deque = deque()  # [(unix_timestamp, tokens_used)]
_token_lock  = threading.Lock()


def _tokens_in_window() -> int:
    now = time.time()
    with _token_lock:
        while _token_log and now - _token_log[0][0] > 60:
            _token_log.popleft()
        return sum(t for _, t in _token_log)


def _record_tokens(n: int) -> None:
    with _token_lock:
        _token_log.append((time.time(), n))


def _estimate_tokens(system: str, user: str) -> int:
    # ~4 chars per token is a reasonable approximation; add 350 for expected output
    return (len(system) + len(user)) // 4 + 350


def _wait_for_budget(estimated: int) -> None:
    while True:
        used = _tokens_in_window()
        if used + estimated <= _TPM_BUDGET:
            return
        # Find how long until the oldest entry expires and frees up room
        with _token_lock:
            oldest_ts = _token_log[0][0] if _token_log else time.time()
        wait = max(1.0, 61.0 - (time.time() - oldest_ts))
        logger.info(
            f"Token budget: {used}/{_TPM_BUDGET} used — "
            f"waiting {wait:.1f}s before next Groq call"
        )
        time.sleep(wait)


# ── Client ─────────────────────────────────────────────────────────────────────

def get_client() -> Groq:
    global _client
    if _client is None:
        _client = Groq(api_key=os.environ["GROQ_API_KEY"])
    return _client


def _parse_retry_after(exc: Exception) -> float | None:
    """Extract the suggested wait time from a Groq 429 error message."""
    text = str(exc)
    match = re.search(r'Please try again in (\d+(?:\.\d+)?)(ms|s)', text)
    if match:
        value = float(match.group(1))
        unit  = match.group(2)
        seconds = value / 1000 if unit == 'ms' else value
        return seconds + 1.0   # small buffer
    return None


# ── Main chat function ─────────────────────────────────────────────────────────

def caption_sketch(sketch_b64: str) -> str:
    """LLaMA-4 Scout Vision describes what a child drew. Returns empty string on failure → caller uses style-only fallback."""
    client = get_client()
    try:
        response = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image_url",
                     "image_url": {"url": f"data:image/png;base64,{sketch_b64}"}},
                    {"type": "text",
                     "text": (
                         "This is a child's hand-drawn sketch on white paper. "
                         "List what is drawn in 3-8 words, objects only, no explanation. "
                         "Example reply: 'a cat, a house, a rainbow'. "
                         "If purely abstract, reply: 'colorful abstract shapes'."
                     )},
                ],
            }],
            max_tokens=60,
        )
        return (response.choices[0].message.content or "").strip()
    except Exception as exc:
        logger.warning(f"caption_sketch failed: {exc}")
        return ""


def chat(system: str, user: str, json_mode: bool = False, max_attempts: int = 6) -> str | dict:
    client    = get_client()
    estimated = _estimate_tokens(system, user)

    # Proactive throttle — wait here if we're close to the TPM limit
    _wait_for_budget(estimated)

    last_error: Exception = RuntimeError("Groq call failed")

    for attempt in range(max_attempts):
        try:
            kwargs: dict = dict(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user",   "content": user},
                ],
            )
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}

            response = client.chat.completions.create(**kwargs)
            content: str = response.choices[0].message.content or "{}"

            # Record actual token usage (or fall back to estimate)
            actual_tokens = (
                response.usage.total_tokens
                if response.usage
                else estimated
            )
            _record_tokens(actual_tokens)

            if not json_mode:
                return content

            try:
                return json.loads(content)
            except json.JSONDecodeError:
                logger.warning("JSON parse failed — attempting repair...")
                repaired = repair_json(content)
                return json.loads(repaired)

        except Exception as exc:
            last_error = exc
            if attempt < max_attempts - 1:
                # Respect Groq's suggested retry-after; fall back to exponential backoff
                retry_after = _parse_retry_after(exc)
                delay = retry_after if retry_after is not None else min(2.0 ** attempt, 30.0)
                logger.warning(
                    f"Groq attempt {attempt + 1} failed ({exc}), retrying in {delay:.1f}s..."
                )
                time.sleep(delay)

    raise RuntimeError(f"Groq failed after {max_attempts} attempts: {last_error}") from last_error
