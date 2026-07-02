"""Smoke tests — import graph works, models validate, CLI --help succeeds."""
from __future__ import annotations

import subprocess
import sys

import pytest

from personacraft.models import Orchestration, Persona


def test_persona_roundtrip():
    p = Persona(
        name="critic",
        description="finds holes",
        system_prompt="You look for logical inconsistencies.",
        tools=["Read"],
    )
    dumped = p.model_dump()
    p2 = Persona(**dumped)
    assert p == p2


def test_orchestration_defaults():
    o = Orchestration(task="foo", goal="do the thing", agents=["a", "b"], aggregator="c")
    assert o.pattern == "parallel_fanout"
    assert o.rounds == 1


def test_orchestration_pattern_validation():
    with pytest.raises(Exception):
        Orchestration(task="x", goal="y", agents=[], pattern="not-a-pattern")


def test_cli_version_runs():
    """CLI must at least run --help and version without needing an API key."""
    result = subprocess.run(
        [sys.executable, "-m", "personacraft.cli", "version"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0
    assert "personacraft" in result.stdout


def test_cli_help_runs():
    result = subprocess.run(
        [sys.executable, "-m", "personacraft.cli", "--help"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0
    assert "plan" in result.stdout
    assert "run" in result.stdout
