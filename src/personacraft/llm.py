"""Thin wrapper around the Anthropic SDK.

The LLM layer is intentionally minimal: given a system prompt and a user message,
return the assistant's text. No streaming, no tool use in v0.1. Prompt caching
is enabled on the system prompt because it's often reused across agents in a
single task.
"""
from __future__ import annotations

import os

from anthropic import Anthropic

DEFAULT_MODEL = "claude-sonnet-4-5"
_client: Anthropic | None = None


def get_client() -> Anthropic:
    """Return a memoized Anthropic client.

    Requires ANTHROPIC_API_KEY in env.
    """
    global _client
    if _client is None:
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY not set. Export it or use a .env loader."
            )
        _client = Anthropic(api_key=api_key)
    return _client


def call(
    system: str,
    user: str,
    model: str = DEFAULT_MODEL,
    max_tokens: int = 8000,
    cache_system: bool = True,
) -> str:
    """One-shot call: (system, user) -> assistant text.

    `cache_system=True` marks the system prompt for prompt caching. Beneficial
    when many agents share task context but differ only in persona.
    """
    client = get_client()

    system_blocks: list[dict] = [
        {"type": "text", "text": system}
    ]
    if cache_system:
        system_blocks[0]["cache_control"] = {"type": "ephemeral"}

    resp = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system_blocks,
        messages=[{"role": "user", "content": user}],
    )
    parts = [b.text for b in resp.content if b.type == "text"]
    return "".join(parts)
