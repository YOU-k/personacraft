"""LLM backends — two ways to call Claude.

1. `cli` — subprocess to `claude -p --append-system-prompt ...`
   Uses your existing Claude Code OAuth login. No API key needed.
   Default when `claude` is on PATH and ANTHROPIC_API_KEY is unset.

2. `api` — direct Anthropic SDK.
   Needs ANTHROPIC_API_KEY. Faster (no Node startup per call), supports
   prompt caching directly.

Force a backend via PERSONACRAFT_BACKEND=cli|api. Otherwise auto-detected.
"""
from __future__ import annotations

import os
import shutil
import subprocess

DEFAULT_MODEL = "claude-sonnet-4-5"
_backend_fn = None  # lazy


_NO_TOOLS_LIST = (
    "Bash Read Write Edit MultiEdit NotebookEdit WebFetch WebSearch "
    "Agent TaskCreate TaskUpdate Grep Glob NotebookRead"
)


def _cli_backend(
    system: str,
    user: str,
    model: str = DEFAULT_MODEL,
    max_tokens: int = 8000,
    cache_system: bool = True,
) -> str:
    """Call Claude via `claude` CLI. Reuses your Claude Code login.

    All tools are explicitly disallowed — sub-agents must reply with inline
    text only. Otherwise Claude Code tries to Write review files and returns
    only a summary in-band.
    """
    del max_tokens, cache_system  # CLI doesn't expose these
    # Send user prompt via stdin so it's not eaten by the variadic
    # --disallowedTools option.
    cmd = [
        "claude",
        "-p",
        "--append-system-prompt",
        system,
        "--disallowedTools",
        _NO_TOOLS_LIST,
    ]
    if model and model != DEFAULT_MODEL:
        cmd.extend(["--model", model])

    result = subprocess.run(
        cmd,
        input=user,
        capture_output=True,
        text=True,
        timeout=900,  # 15 min per agent — some critiques are long
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"claude CLI failed (exit {result.returncode}):\n{result.stderr}"
        )
    return result.stdout.strip()


def _api_backend(
    system: str,
    user: str,
    model: str = DEFAULT_MODEL,
    max_tokens: int = 8000,
    cache_system: bool = True,
) -> str:
    """Call Claude via Anthropic SDK. Needs ANTHROPIC_API_KEY."""
    try:
        from anthropic import Anthropic
    except ImportError as e:
        raise RuntimeError(
            "anthropic SDK not installed. Either `pip install anthropic` or "
            "set PERSONACRAFT_BACKEND=cli to use the claude CLI backend."
        ) from e

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY not set. Either export it or set "
            "PERSONACRAFT_BACKEND=cli to use the claude CLI backend."
        )
    client = Anthropic(api_key=api_key)

    system_blocks: list[dict] = [{"type": "text", "text": system}]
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


def _pick_backend():
    global _backend_fn
    if _backend_fn is not None:
        return _backend_fn

    forced = os.environ.get("PERSONACRAFT_BACKEND", "").lower()
    if forced == "cli":
        _backend_fn = _cli_backend
    elif forced == "api":
        _backend_fn = _api_backend
    elif os.environ.get("ANTHROPIC_API_KEY"):
        _backend_fn = _api_backend
    elif shutil.which("claude"):
        _backend_fn = _cli_backend
    else:
        raise RuntimeError(
            "No LLM backend available. Either:\n"
            "  - Install claude CLI (npm i -g @anthropic-ai/claude-code) and log in, or\n"
            "  - Set ANTHROPIC_API_KEY from console.anthropic.com"
        )
    return _backend_fn


def current_backend_name() -> str:
    fn = _pick_backend()
    return "cli" if fn is _cli_backend else "api"


def call(
    system: str,
    user: str,
    model: str = DEFAULT_MODEL,
    max_tokens: int = 8000,
    cache_system: bool = True,
) -> str:
    """Route to the active backend."""
    return _pick_backend()(system, user, model, max_tokens, cache_system)
