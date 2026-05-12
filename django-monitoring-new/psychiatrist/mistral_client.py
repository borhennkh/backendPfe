"""
Minimal Mistral chat-completions client (no SDK dependency).

We do this without `mistralai` to keep the deps surface small. The Mistral
chat API is OpenAI-compatible enough for our needs (`/chat/completions`).
"""

from __future__ import annotations

import json
import logging
from typing import Optional

import urllib.request
import urllib.error
from django.conf import settings


log = logging.getLogger('psychiatrist.mistral')


class MistralError(RuntimeError):
    pass


def call_mistral(
    prompt: str, *, system: Optional[str] = None,
    response_format_json: bool = False, max_tokens: int = 1500,
    temperature: float = 0.2, model: Optional[str] = None,
    timeout: int = 30,
) -> str:
    """Synchronous call to the Mistral chat-completions endpoint.

    Returns the assistant message string. Raises MistralError on transport
    / parsing failures. Caller is responsible for retry policy.
    """
    api_key = getattr(settings, 'MISTRAL_API_KEY', '')
    if not api_key:
        # In dev or unconfigured envs we don't hard-fail — we surface the
        # absence so callers can fall back to deterministic heuristics.
        raise MistralError('MISTRAL_API_KEY not configured')

    base = getattr(settings, 'MISTRAL_BASE_URL', 'https://api.mistral.ai/v1').rstrip('/')
    model_name = model or getattr(settings, 'MISTRAL_MODEL', 'mistral-small-latest')

    messages = []
    if system:
        messages.append({'role': 'system', 'content': system})
    messages.append({'role': 'user', 'content': prompt})

    body = {
        'model': model_name,
        'messages': messages,
        'temperature': temperature,
        'max_tokens': max_tokens,
    }
    if response_format_json:
        body['response_format'] = {'type': 'json_object'}

    req = urllib.request.Request(
        url=f'{base}/chat/completions',
        method='POST',
        data=json.dumps(body).encode('utf-8'),
        headers={
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Authorization': f'Bearer {api_key}',
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as exc:
        raise MistralError(f'Mistral HTTP {exc.code}: {exc.read().decode("utf-8", "replace")[:200]}') from exc
    except urllib.error.URLError as exc:
        raise MistralError(f'Mistral URL error: {exc.reason}') from exc
    except Exception as exc:  # noqa: BLE001
        raise MistralError(f'Mistral unknown error: {exc}') from exc

    try:
        return payload['choices'][0]['message']['content']
    except (KeyError, IndexError, TypeError) as exc:
        raise MistralError(f'Mistral payload missing content: {payload}') from exc


def call_mistral_json(prompt: str, *, system: Optional[str] = None, **kwargs) -> dict:
    raw = call_mistral(prompt, system=system, response_format_json=True, **kwargs)
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        # Sometimes the model emits surrounding markdown. Strip fences.
        cleaned = raw.strip()
        if cleaned.startswith('```'):
            cleaned = cleaned.strip('`')
            if cleaned.lower().startswith('json'):
                cleaned = cleaned[4:].lstrip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            log.warning('Mistral returned non-JSON: %s', raw[:200])
            raise MistralError('Mistral did not return parseable JSON') from exc
