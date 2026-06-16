"""One helper every seat uses to think with Claude.

Seats that reason (the prospector's judge, the researcher's brief, the reporter's
summary) call complete_json(). It sends a payload to Claude with a system prompt
from a file, parses strict JSON back, and falls back to a plain Python function
when there is no API key or the call fails. That keeps the whole team runnable
offline, and keeps the reasoning prompts in prompts/ where you can tune them
without touching code.
"""

from __future__ import annotations

import json
import os
from typing import Callable, Optional

DEFAULT_MODEL = "claude-sonnet-4-6"


def have_key() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY"))


def load_prompt(path: str) -> str:
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def complete_json(prompt_path: str, payload: dict, *, fallback: Callable[[], dict],
                  offline: bool = False, model: str = DEFAULT_MODEL,
                  temperature: float = 0.0, max_tokens: int = 600) -> dict:
    """Return a parsed JSON dict from Claude, or fallback() if offline / no key /
    any failure. Never raises on a model error: a seat should degrade, not crash."""
    if offline or not have_key():
        return fallback()
    try:
        import anthropic
    except ImportError:
        return fallback()
    try:
        client = anthropic.Anthropic()
        msg = client.messages.create(
            model=model, max_tokens=max_tokens, temperature=temperature,
            system=load_prompt(prompt_path),
            messages=[{"role": "user", "content": json.dumps(payload)}],
        )
        return json.loads(msg.content[0].text)
    except Exception:
        return fallback()
