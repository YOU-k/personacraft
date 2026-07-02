"""Orchestrator — dispatches an Orchestration to the matching pattern runner."""
from __future__ import annotations

from pathlib import Path

import yaml

from personacraft.models import Orchestration
from personacraft.patterns import run_parallel_fanout


def load_orchestration(path: Path) -> Orchestration:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return Orchestration(**data)


def resolve_inputs(orchestration: Orchestration, project_root: Path) -> str:
    """Resolve orchestration.inputs into a single string task_input.

    Values can be:
      - file path relative to project_root → read file, embed contents
      - inline string → use as-is
    All values are concatenated with headers.
    """
    if not orchestration.inputs:
        return orchestration.goal

    chunks = [f"# 任务目标\n\n{orchestration.goal}\n"]
    for name, value in orchestration.inputs.items():
        chunks.append(f"\n## {name}\n")
        # Only try as file path if it plausibly looks like one (short, no newlines).
        # Otherwise treat as inline string.
        if len(value) < 250 and "\n" not in value:
            try:
                maybe_path = project_root / value
                if maybe_path.is_file():
                    chunks.append(maybe_path.read_text(encoding="utf-8"))
                    continue
            except OSError:
                pass  # value contains chars that aren't valid path
        chunks.append(value)
    return "\n".join(chunks)


def run(orchestration: Orchestration, project_root: Path) -> Path:
    """Dispatch to the right pattern runner and return the session directory."""
    task_input = resolve_inputs(orchestration, project_root)

    if orchestration.pattern == "parallel_fanout":
        return run_parallel_fanout(orchestration, task_input, project_root)
    else:
        raise NotImplementedError(
            f"Pattern '{orchestration.pattern}' not implemented yet in v0.1. "
            f"Only parallel_fanout is supported."
        )
