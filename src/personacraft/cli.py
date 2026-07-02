"""personacraft CLI — the entry point users touch.

Commands:
  pc plan <task-file>       Architect designs personas + orchestration from a task file.
  pc run <task-name>        Execute the orchestration for that task.
  pc list                   Show all registered personas.
  pc version                Print version.
"""
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from personacraft import __version__
from personacraft.architect import plan as architect_plan
from personacraft.llm import current_backend_name
from personacraft.orchestrator import load_orchestration, run as orchestrator_run
from personacraft.registry import list_personas

app = typer.Typer(
    name="personacraft",
    help="Multi-agent orchestration framework.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()


@app.command()
def version() -> None:
    """Print version and active LLM backend."""
    console.print(f"personacraft {__version__}")
    try:
        console.print(f"backend: {current_backend_name()}")
    except RuntimeError as e:
        console.print(f"[yellow]backend: not available[/yellow]  ({e})")


@app.command("plan")
def plan_cmd(
    task_file: Path = typer.Argument(
        ..., exists=True, help="File containing the task description (natural language)."
    ),
    project: Path = typer.Option(
        Path.cwd(), "--project", help="Project root (default: cwd)."
    ),
) -> None:
    """Persona Architect reads a task description and generates personas + orchestration."""
    task_desc = task_file.read_text(encoding="utf-8")
    console.print(f"[bold]Task:[/bold] {task_file.name}")
    personas, orch = architect_plan(task_desc, project_root=project, save=True)
    console.print(
        f"\n[green]Generated {len(personas)} personas:[/green] "
        + ", ".join(p.name for p in personas)
    )
    console.print(f"[green]Orchestration:[/green] {orch.task} ({orch.pattern})")
    console.print(
        f"\n[dim]Next:[/dim] pc run {orch.task} --project {project}"
    )


@app.command("run")
def run_cmd(
    task: str = typer.Argument(..., help="Task name (matches .orchestrations/<task>.yaml)."),
    project: Path = typer.Option(
        Path.cwd(), "--project", help="Project root (default: cwd)."
    ),
) -> None:
    """Execute an orchestration."""
    orch_path = project / ".orchestrations" / f"{task}.yaml"
    if not orch_path.exists():
        console.print(f"[red]Orchestration not found: {orch_path}[/red]")
        console.print(f"[dim]Run 'pc plan <task-file>' first to generate one.[/dim]")
        raise typer.Exit(1)

    orch = load_orchestration(orch_path)
    session_dir = orchestrator_run(orch, project_root=project)
    console.print(f"\n[bold green]Done.[/bold green] Session at: {session_dir}")


@app.command("list")
def list_cmd(
    project: Path = typer.Option(
        Path.cwd(), "--project", help="Project root (default: cwd)."
    ),
) -> None:
    """List all registered personas."""
    rows = list_personas(project)
    if not rows:
        console.print("[dim]No personas registered.[/dim]")
        return
    table = Table(title="Personas")
    table.add_column("Name", style="cyan")
    table.add_column("Scope", style="yellow")
    table.add_column("Description")
    table.add_column("Tools", style="dim")
    for name, scope, persona in rows:
        table.add_row(name, scope, persona.description, ",".join(persona.tools) or "-")
    console.print(table)


if __name__ == "__main__":
    app()
