"""Persona Architect — the meta-agent that designs new personas.

Given a natural-language task description and a rough list of desired roles,
the Architect produces:
  1. A Persona definition per role (system_prompt, tools, output_format)
  2. An Orchestration recipe (pattern, agents, aggregator, rounds)

The Architect itself uses the LLM. Its output is validated against the
Persona/Orchestration pydantic models; malformed output is retried once.
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml
from rich.console import Console

from personacraft.llm import call
from personacraft.models import Orchestration, Persona
from personacraft.registry import save_persona

console = Console()

ARCHITECT_SYSTEM_PROMPT = """You are the Persona Architect, a meta-agent that designs multi-agent systems.

Given a task description and desired role list, you produce:
1. One Persona spec per role (name, description, system_prompt, tools, output_format).
2. One Orchestration recipe (task, goal, pattern, agents, aggregator, rounds).

Rules:
- Write persona system_prompts that are CONCRETE and DIRECTIVE. State the persona's
  identity, what they judge harshly, what they refuse to accept, and their output format.
- Personas should have SHARP, non-overlapping perspectives. If two personas would
  produce similar critiques, merge them or make one focus on a different dimension.
- Choose the ORCHESTRATION PATTERN carefully:
  * parallel_fanout — N agents work independently, then an aggregator synthesizes.
    Use for peer-review, brainstorming, multi-perspective critique.
  * pipeline — A → B → C, each transforms the previous. Use for staged workflows.
  * debate — A vs B, alternating rebuttals, judge decides. Use for contested calls.
- Always specify an AGGREGATOR persona for parallel_fanout. The aggregator should
  itself be a distinct persona (e.g. "senior editor who resolves conflicts") not just
  "combine the outputs".
- Tools: default to ["Read"]. Grant Write only to aggregators or the final writer.

Output ONLY a single JSON object with this exact structure — no prose, no code fences:

{
  "personas": [
    {
      "name": "kebab-case-name",
      "description": "one-line role summary",
      "system_prompt": "full multi-paragraph system prompt in Chinese if the user's task is Chinese, else English",
      "tools": ["Read"],
      "output_format": "markdown"
    }
  ],
  "orchestration": {
    "task": "kebab-case-task-id",
    "goal": "one-sentence description of what the run produces",
    "pattern": "parallel_fanout",
    "agents": ["persona-name-1", "persona-name-2"],
    "aggregator": "aggregator-name-or-null",
    "inputs": {},
    "rounds": 1
  }
}
"""


def plan(
    task_description: str,
    project_root: Path,
    save: bool = True,
) -> tuple[list[Persona], Orchestration]:
    """Ask the Architect to design a multi-agent setup for `task_description`.

    Returns (personas, orchestration). If save=True, personas are written to
    project's personas/ dir and orchestration to .orchestrations/.
    """
    console.print("[bold cyan]Persona Architect thinking...[/bold cyan]")
    raw = call(system=ARCHITECT_SYSTEM_PROMPT, user=task_description)

    # Strip any accidental markdown fences
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```", 2)[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.rsplit("```", 1)[0]

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"Architect returned malformed JSON: {e}\n\nRaw output:\n{raw}") from e

    personas = [Persona(**p) for p in data["personas"]]
    orchestration = Orchestration(**data["orchestration"])

    if save:
        for p in personas:
            save_persona(p, project_root, scope="project")
        orch_dir = project_root / ".orchestrations"
        orch_dir.mkdir(parents=True, exist_ok=True)
        orch_path = orch_dir / f"{orchestration.task}.yaml"
        orch_path.write_text(
            yaml.safe_dump(orchestration.model_dump(), allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        console.print(
            f"[green]Wrote {len(personas)} personas and {orch_path.relative_to(project_root)}[/green]"
        )

    return personas, orchestration
