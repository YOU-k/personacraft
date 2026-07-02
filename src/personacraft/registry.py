"""Persona registry — load/save persona definitions.

Personas live in two places:
- Global: ~/.personacraft/personas/*.yaml (shared across projects)
- Project: ./personas/*.yaml (project-specific overrides)

Project takes precedence over global on name conflicts.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from personacraft.models import Persona

GLOBAL_DIR = Path.home() / ".personacraft" / "personas"


def _project_dir(project_root: Path) -> Path:
    return project_root / "personas"


def load_persona(name: str, project_root: Path) -> Persona:
    """Load a persona by name, project taking precedence."""
    for base in (_project_dir(project_root), GLOBAL_DIR):
        p = base / f"{name}.yaml"
        if p.exists():
            data = yaml.safe_load(p.read_text(encoding="utf-8"))
            return Persona(**data)
    raise FileNotFoundError(
        f"Persona '{name}' not found in {_project_dir(project_root)} or {GLOBAL_DIR}"
    )


def save_persona(persona: Persona, project_root: Path, scope: str = "project") -> Path:
    """Save a persona; scope in {'project','global'}."""
    base = _project_dir(project_root) if scope == "project" else GLOBAL_DIR
    base.mkdir(parents=True, exist_ok=True)
    path = base / f"{persona.name}.yaml"
    path.write_text(
        yaml.safe_dump(persona.model_dump(), allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    return path


def list_personas(project_root: Path) -> list[tuple[str, str, Persona]]:
    """List all available personas with scope tag. Project overrides global."""
    seen: dict[str, tuple[str, Persona]] = {}
    # Global first, then project (project overrides)
    for scope, base in [("global", GLOBAL_DIR), ("project", _project_dir(project_root))]:
        if not base.exists():
            continue
        for p in sorted(base.glob("*.yaml")):
            data = yaml.safe_load(p.read_text(encoding="utf-8"))
            persona = Persona(**data)
            seen[persona.name] = (scope, persona)
    return [(name, scope, persona) for name, (scope, persona) in seen.items()]
