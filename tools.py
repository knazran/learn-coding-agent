"""Tools: the things that make an agent a *coding* agent.

An LLM alone can only produce text. Tools are what let it touch the world:
read files, write files, run shell commands. Each tool has:

  - a name + JSON schema  (so the model knows how to call it)
  - an execute() function   (what actually happens when it's called)

The agent loop asks the registry for schemas, hands them to the model,
then dispatches any tool calls back here for execution.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class Tool:
    name: str
    description: str
    # JSON schema for the tool's arguments (what you send to the model).
    parameters: dict[str, Any]
    # The function that runs when the model calls this tool.
    execute: Callable[..., str]


# --- Individual tool implementations (all stubs for now) -------------------


def read_file(path: str) -> str:
    """Return the contents of a file."""
    # STUB: open(path).read() with sensible error handling.
    raise NotImplementedError


def write_file(path: str, content: str) -> str:
    """Write content to a file; return a short confirmation."""
    # STUB: write the file, maybe create parent dirs, return "wrote N bytes".
    raise NotImplementedError


def run_bash(command: str) -> str:
    """Run a shell command and return its combined stdout/stderr."""
    # STUB: subprocess.run(...). Think about timeouts + safety before shipping.
    raise NotImplementedError


# --- Registry --------------------------------------------------------------


class ToolRegistry:
    """Holds the available tools and dispatches calls to them."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def schemas(self) -> list[dict[str, Any]]:
        """The list of tool schemas to pass to the model (OpenAI format)."""
        return [
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.parameters,
                },
            }
            for t in self._tools.values()
        ]

    def dispatch(self, name: str, arguments: dict[str, Any]) -> str:
        """Execute one tool call and return its result as text."""
        tool = self._tools.get(name)
        if tool is None:
            return f"Error: unknown tool '{name}'"
        return tool.execute(**arguments)


def default_registry() -> ToolRegistry:
    """Build a registry with the standard coding tools wired in."""
    registry = ToolRegistry()
    # TODO: register read_file / write_file / run_bash with real schemas.
    # Example:
    # registry.register(Tool(
    #     name="read_file",
    #     description="Read a file from disk.",
    #     parameters={
    #         "type": "object",
    #         "properties": {"path": {"type": "string"}},
    #         "required": ["path"],
    #     },
    #     execute=read_file,
    # ))
    return registry
