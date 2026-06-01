"""
Minimal OpenAI-compatible chat-completions client.

Originally written for Mistral. Now also auto-falls back to Groq when the
Mistral key is unset but a Groq key is available — both expose an
OpenAI-compatible `/v1/chat/completions` endpoint, so the same urllib call
works for either provider. Function name kept (`call_mistral`) for
backwards compat with the existing analyzer + ask views.

Provider resolution order:
  1. MISTRAL_API_KEY env / settings → Mistral
  2. GROQ_API_KEY  env / settings → Groq (shared with the storyteller stack)
  3. raise MistralError → caller falls back to canned/heuristic answer
"""

from __future__ import annotations

import json
import logging
import os
from typing import Optional

import urllib.request
import urllib.error
from django.conf import settings


log = logging.getLogger('psychiatrist.mistral')


class MistralError(RuntimeError):
    pass


def _env(name: str, default: str = '') -> str:
    """Read first from Django settings (if set), then from raw env. Django
    settings.py doesn't import these by default, so the env fallback is what
    actually matters in production."""
    val = getattr(settings, name, '') or os.environ.get(name, default)
    return val.strip() if isinstance(val, str) else default


def _resolve_provider(model_override: Optional[str]) -> tuple[str, str, str, str]:
    """Pick which provider to call. Returns (provider_name, api_key, base_url, model_name)."""
    mistral_key = _env('MISTRAL_API_KEY')
    if mistral_key:
        return (
            'mistral',
            mistral_key,
            _env('MISTRAL_BASE_URL', 'https://api.mistral.ai/v1').rstrip('/'),
            model_override or _env('MISTRAL_MODEL', 'mistral-small-latest'),
        )
    groq_key = _env('GROQ_API_KEY')
    if groq_key:
        return (
            'groq',
            groq_key,
            _env('GROQ_BASE_URL', 'https://api.groq.com/openai/v1').rstrip('/'),
            # llama-3.1-8b-instant matches the storyteller default + has
            # generous free-tier quota for short Q&A like the Ask box.
            model_override or _env('GROQ_MODEL', 'llama-3.1-8b-instant'),
        )
    raise MistralError(
        'No LLM key configured (set MISTRAL_API_KEY or GROQ_API_KEY).',
    )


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
    provider, api_key, base, model_name = _resolve_provider(model)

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
        raise MistralError(f'{provider} HTTP {exc.code}: {exc.read().decode("utf-8", "replace")[:200]}') from exc
    except urllib.error.URLError as exc:
        raise MistralError(f'{provider} URL error: {exc.reason}') from exc
    except Exception as exc:  # noqa: BLE001
        raise MistralError(f'{provider} unknown error: {exc}') from exc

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
