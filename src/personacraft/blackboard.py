"""Session blackboard — an append-only log of everything that happens in a run.

Every agent output is written to `.sessions/<timestamp>/round-N-<agent>.md`.
The blackboard is what agents in later rounds read to see prior work.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from personacraft.models import AgentOutput


class Blackboard:
    def __init__(self, project_root: Path, task: str, output_dir: str = ".sessions"):
        stamp = datetime.utcnow().strftime("%Y-%m-%dT%H-%M-%S")
        self.dir = project_root / output_dir / f"{stamp}-{task}"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.outputs: list[AgentOutput] = []

    def write(self, output: AgentOutput) -> Path:
        self.outputs.append(output)
        fname = f"round-{output.round}-{output.agent}.md"
        path = self.dir / fname
        header = f"# {output.agent} · round {output.round}\n\n"
        path.write_text(header + output.content, encoding="utf-8")
        return path

    def gather_round(self, round: int) -> list[AgentOutput]:
        return [o for o in self.outputs if o.round == round]

    def render_prior_rounds(self, max_round: int) -> str:
        """Concatenate all outputs from rounds <= max_round for the next round to read."""
        chunks = []
        for r in range(1, max_round + 1):
            for output in self.gather_round(r):
                chunks.append(f"\n## {output.agent} (round {r})\n\n{output.content}\n")
        return "".join(chunks)

    def write_final(self, name: str, content: str) -> Path:
        path = self.dir / f"{name}.md"
        path.write_text(content, encoding="utf-8")
        return path
