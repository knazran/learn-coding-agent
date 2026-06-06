"""The Agent: the heart of the whole thing — the agentic loop.

A coding agent is, at its core, this loop:

    user types a task
      |
      v
    +-----------------------------------------------+
    |  send conversation + tools to the model       |
    |    -> model replies with text and/or          |
    |       a request to call some tools             |
    |  if tool calls: run them, append results,     |
    |                 loop again                     |
    |  if no tool calls: show text, wait for user   |
    +-----------------------------------------------+

That inner box is `_run_until_settled()`. Once you understand it, you
understand coding agents. Everything else is detail.
"""

from __future__ import annotations

from typing import Any

from config import Config
from llm import LLMClient
from tools import default_registry


class Agent:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.llm = LLMClient(
            model=config.model,
            account_id=config.cf_account_id,
            gateway_id=config.cf_gateway_id,
            api_token=config.cf_api_token,
            aig_token=config.cf_aig_token,
        )
        self.tools = default_registry()
        # The running conversation. Starts with the system prompt.
        self.messages: list[dict[str, Any]] = [
            {"role": "system", "content": config.system_prompt},
        ]

    # --- Public entry point -------------------------------------------------

    def run(self) -> None:
        print("Hello! I'm a coding agent. Type a task (Ctrl-D to quit).")
        while True:
            try:
                user_input = input("\n> ")
            except EOFError:
                print("\nbye")
                break

            self.messages.append({"role": "user", "content": user_input})
            self._run_until_settled()

    # --- The agentic loop ---------------------------------------------------

    def _run_until_settled(self) -> None:
        """Keep calling the model + running tools until it stops asking.

        One pass = one model turn. If the model requests tools, we run
        them, feed the results back, and go around again. We stop when
        the model returns a plain text answer (no tool calls), or when
        we hit the iteration cap.
        """
        for _ in range(self.config.max_iterations):
            response = self.llm.complete(
                messages=self.messages,
                tools=self.tools.schemas(),
            )

            self.messages.append(
                {
                    "role": "assistant",
                    "content": response.text,
                    "tool_calls": response.tool_calls,
                }
            )

            # No tool calls => the model is done with this task.
            if not response.tool_calls:
                if response.text:
                    print(response.text)
                return

            # Otherwise: run each requested tool, append results, loop.
            for call in response.tool_calls:
                result = self.tools.dispatch(call.name, call.arguments)
                self.messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": result,
                    }
                )
        else:
            print("(stopped: hit max_iterations)")
