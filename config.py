"""Configuration loading.

A coding agent needs to know, at minimum:
  - which model to call
  - what API key to authenticate with
  - safety limits (e.g. max loop iterations so it can't run forever)

Keep this dead simple. Read from environment variables first; add CLI
flags or a TOML/JSON file later if you want.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Config:
    """All the knobs the agent needs to run."""

    model: str = "claude-opus-4-8"
    api_key: str = ""
    system_prompt: str = "You are a helpful terminal-based coding agent."
    # Cap how many LLM<->tool round-trips happen before we give up.
    max_iterations: int = 25


def load_config() -> Config:
    """Build a Config object.

    TODO: read os.environ["ANTHROPIC_API_KEY"], parse argv, load a file...
    For now, return defaults so the scaffold imports and runs.
    """
    # STUB: replace with real env/flag/file parsing.
    return Config()
