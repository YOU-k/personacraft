"""Data models for personas, orchestrations, and agent I/O."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Persona(BaseModel):
    """A reusable agent role definition."""

    name: str
    description: str = Field(description="One-line summary shown in registry list.")
    system_prompt: str = Field(description="Full system prompt for this persona.")
    tools: list[str] = Field(default_factory=list, description="Tool names this agent may use.")
    output_format: str = Field(
        default="markdown",
        description="Expected output format hint (markdown/json/yaml).",
    )
    model: str | None = Field(
        default=None,
        description="Override model. If None, orchestrator picks.",
    )


class Orchestration(BaseModel):
    """A recipe for running a multi-agent task."""

    task: str = Field(description="Short task identifier, e.g. 'lbti-review'.")
    goal: str = Field(description="Natural-language description of the task.")
    pattern: Literal["parallel_fanout", "pipeline", "debate"] = "parallel_fanout"
    agents: list[str] = Field(description="Persona names participating.")
    aggregator: str | None = Field(
        default=None,
        description="Persona name that synthesizes agent outputs (parallel_fanout).",
    )
    inputs: dict[str, str] = Field(
        default_factory=dict,
        description="Named input references. Values are file paths (relative to project) or literal strings.",
    )
    output_dir: str = Field(
        default=".sessions",
        description="Where to write session logs and final output.",
    )
    rounds: int = Field(default=1, description="Number of rounds (1 for simple fanout).")


class AgentOutput(BaseModel):
    """One agent's output in a session."""

    agent: str
    round: int
    content: str
    metadata: dict = Field(default_factory=dict)
