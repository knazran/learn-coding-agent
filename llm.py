"""The LLM client: the single place that talks to the model.

This is deliberately isolated so the agent loop doesn't care *how* the
model is reached. Here we call the Cloudflare Workers AI REST API with a
plain HTTP POST, routed through the AI Gateway via the `cf-aig-gateway-id`
header — so every call is logged, cached, and tracked by the Gateway.

The request mirrors this curl:

    curl -X POST https://api.cloudflare.com/client/v4/accounts/{acct}/ai/run \
      --header "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
      --header "cf-aig-gateway-id: default" \
      --header "Content-Type: application/json" \
      --data '{"model": "@cf/...", "input": {"messages": [...]}}'

The agent speaks a small, provider-neutral message format (plain dicts).
This file translates that to/from the Workers AI shape, so swapping
providers later means rewriting only this file.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

import requests

# Account-level Workers AI endpoint. Gateway routing is done by header.
RUN_URL = "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run"
REQUEST_TIMEOUT = 60  # seconds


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
    def __init__(
        self,
        model: str,
        account_id: str,
        gateway_id: str,
        api_token: str,
        aig_token: str = "",
    ) -> None:
        self.model = model
        self.url = RUN_URL.format(account_id=account_id)

        self.headers = {
            "Authorization": f"Bearer {api_token}",
            # This header is what routes the request through the AI Gateway.
            "cf-aig-gateway-id": gateway_id,
            "Content-Type": "application/json",
        }

    def complete(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        """Send the conversation to the model and get one response."""
        payload: dict[str, Any] = {
            "model": self.model,
            "input": {"messages": self._to_workers_ai(messages)},
        }
        if tools:
            payload["input"]["tools"] = tools

        response = requests.post(
            self.url, headers=self.headers, json=payload, timeout=REQUEST_TIMEOUT
        )
        print(response.json())
        response.raise_for_status()
        return self._from_workers_ai(response.json())

    # --- Translation: our generic format <-> Workers AI's shape -----------

    def _to_workers_ai(self, messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Convert our plain-dict messages into the request format.

        The /ai/run endpoint speaks the OpenAI dialect, so tool calls are
        wrapped in a 'function' object (arguments as a JSON string) and
        tool results are keyed by tool_call_id.
        """
        out: list[dict[str, Any]] = []

        for msg in messages:
            role = msg["role"]

            if role in ("system", "user"):
                out.append({"role": role, "content": msg["content"]})

            elif role == "assistant":
                m: dict[str, Any] = {
                    "role": "assistant",
                    "content": msg.get("content") or "",
                }
                tool_calls = msg.get("tool_calls") or []
                if tool_calls:
                    m["tool_calls"] = [
                        {
                            "id": call.id,
                            "type": "function",
                            "function": {
                                "name": call.name,
                                "arguments": json.dumps(call.arguments),
                            },
                        }
                        for call in tool_calls
                    ]
                out.append(m)

            elif role == "tool":
                out.append(
                    {
                        "role": "tool",
                        "tool_call_id": msg["tool_call_id"],
                        "content": msg["content"],
                    }
                )

        return out

    def _from_workers_ai(self, data: dict[str, Any]) -> LLMResponse:
        """Convert a Workers AI response into our LLMResponse.

        The /ai/run response is an OpenAI-style chat completion nested
        under `result`: result.choices[0].message.{content, tool_calls}.
        """
        if not data.get("success", True):
            raise RuntimeError(f"Workers AI error: {data.get('errors')}")

        choices = data.get("result", {}).get("choices") or []
        if not choices:
            return LLMResponse()
        message = choices[0].get("message", {})
        text = message.get("content") or ""

        tool_calls: list[ToolCall] = []
        for call in message.get("tool_calls") or []:
            function = call.get("function", {})
            arguments = function.get("arguments") or "{}"
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError:
                    arguments = {}
            tool_calls.append(
                ToolCall(
                    id=call.get("id", ""),
                    name=function.get("name", ""),
                    arguments=arguments,
                )
            )

        return LLMResponse(text=text, tool_calls=tool_calls)
