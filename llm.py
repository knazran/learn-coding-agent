"""The LLM client: the single function that talks to the model.

This is deliberately isolated so the agent loop doesn't care *which*
provider you use. Swap the body of `complete()` for the Anthropic SDK,
OpenAI, a local model, etc. — the rest of the codebase stays the same.

The key idea for a coding agent: the model must be able to REQUEST tool
calls. So `complete()` takes the conversation + the list of available
tools, and returns a response that may contain tool-call requests.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolCall:
    """A request from the model to run one tool."""

    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class LLMResponse:
    """What the model gives back on one turn.

    Either it's done talking (text only), or it wants us to run some
    tools (tool_calls populated) and feed the results back.
    """

    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


class LLMClient:
    def __init__(self, model: str, api_key: str) -> None:
        self.model = model
        self.api_key = api_key
        # TODO: construct the real SDK client here, e.g.
        #   self._client = anthropic.Anthropic(api_key=api_key)

    def complete(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        """Send the conversation to the model and get one response.

        Args:
            messages: the running conversation (system/user/assistant/tool).
            tools: JSON-schema descriptions of the tools the model may call.

        Returns:
            An LLMResponse — text to show the user and/or tool calls to run.
        """
        # STUB: call the real model API and translate its response into
        # an LLMResponse. For now, pretend the model just echoed back.
        raise NotImplementedError("Wire up your model provider in llm.complete()")
