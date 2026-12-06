"""Local language model (Ollama, `llm` compose profile). Nothing leaves the server.

Callers must treat None as "no model": the feature then falls back to its non-AI behaviour.
"""

import json
import logging
import urllib.error
import urllib.request

from django.conf import settings

log = logging.getLogger(__name__)


def chat(system: str, user: str, max_tokens: int | None = None) -> str | None:
    """One-shot chat completion. None when the model is not configured or not reachable."""
    if not settings.LLM_URL:
        return None
    body = json.dumps({
        "model": settings.LLM_MODEL, "stream": False,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "options": {"temperature": 0.1, "num_predict": max_tokens or settings.LLM_MAX_TOKENS},
    }).encode()
    req = urllib.request.Request(f"{settings.LLM_URL.rstrip('/')}/api/chat", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=settings.LLM_TIMEOUT) as res:
            return json.load(res)["message"]["content"].strip()
    except (OSError, urllib.error.URLError, KeyError, ValueError):
        log.warning("Local LLM unavailable at %s", settings.LLM_URL, exc_info=True)
        return None
