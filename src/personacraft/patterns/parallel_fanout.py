"""Parallel fan-out pattern.

Round 1: all agents receive the same task input and run in parallel.
(Optional) Round 2+: each agent sees prior rounds' blackboard and revises.
Final: aggregator reads all agent outputs and produces the synthesis.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from rich.console import Console

from personacraft.blackboard import Blackboard
from personacraft.llm import call
from personacraft.models import AgentOutput, Orchestration, Persona
from personacraft.registry import load_persona

console = Console()


_INLINE_ONLY_PREFIX = (
    "重要：你不能使用任何工具（不要 Write / Read / Bash / 建议写文件）。"
    "你的完整答案必须作为本次回复的**内联文本**给出。回复长度不设限，"
    "该长就长，不要压缩成摘要。\n\n---\n\n"
)


def _run_agent(
    persona: Persona,
    task_input: str,
    round: int,
    prior_context: str = "",
) -> AgentOutput:
    """Execute one agent and return its output."""
    user_msg = _INLINE_ONLY_PREFIX + task_input
    if prior_context:
        user_msg = (
            _INLINE_ONLY_PREFIX
            + f"以下是本轮开始前，其他 agent 已经给出的评审（供你参考、也可反驳）：\n\n"
            f"{prior_context}\n\n---\n\n"
            f"现在轮到你（{persona.name}）从你的独立视角给出评审：\n\n{task_input}"
        )
    text = call(system=persona.system_prompt, user=user_msg)
    return AgentOutput(agent=persona.name, round=round, content=text)


def run_parallel_fanout(
    orchestration: Orchestration,
    task_input: str,
    project_root: Path,
) -> Path:
    """Execute a parallel_fanout orchestration. Returns path to final synthesis."""
    board = Blackboard(project_root, orchestration.task, orchestration.output_dir)
    console.print(f"[bold]Session dir:[/bold] {board.dir}")

    # Load agent personas
    agents: list[Persona] = [
        load_persona(name, project_root) for name in orchestration.agents
    ]

    for r in range(1, orchestration.rounds + 1):
        console.print(f"\n[bold cyan]── Round {r} ──[/bold cyan]")
        prior = board.render_prior_rounds(r - 1) if r > 1 else ""

        # Run agents in parallel (I/O-bound → threads are fine)
        with ThreadPoolExecutor(max_workers=len(agents)) as pool:
            futures = {
                pool.submit(_run_agent, p, task_input, r, prior): p for p in agents
            }
            for fut in as_completed(futures):
                p = futures[fut]
                out = fut.result()
                path = board.write(out)
                console.print(f"  [green]✓[/green] {p.name} → {path.name}")

    # Aggregator round
    if not orchestration.aggregator:
        console.print("[yellow]No aggregator; parallel outputs are the final result.[/yellow]")
        return board.dir

    console.print("\n[bold cyan]── Aggregator ──[/bold cyan]")
    aggregator = load_persona(orchestration.aggregator, project_root)
    all_outputs = board.render_prior_rounds(orchestration.rounds)
    agg_user = (
        _INLINE_ONLY_PREFIX
        + f"以下是所有 agent 的评审输出。请按你的角色（{aggregator.description}）综合它们，"
        f"给出一份最终的、可执行的建议。\n\n{all_outputs}\n\n---\n\n"
        f"原始任务输入回顾（供你参考）：\n\n{task_input}"
    )
    agg_text = call(system=aggregator.system_prompt, user=agg_user)
    final_path = board.write_final("final-synthesis", agg_text)
    console.print(f"  [green]✓[/green] {aggregator.name} → {final_path.name}")
    return board.dir
