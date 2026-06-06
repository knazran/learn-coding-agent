"""Entry point for the terminal-based coding agent.

The whole program is three steps:

    1. parse config   -> where do API keys / model / settings come from?
    2. init agent      -> wire up the LLM client + the tools it can call
    3. agent.run()     -> start the interactive loop (the "agentic loop")

Everything below `main()` is intentionally thin. The interesting logic
lives in agent.py (the loop) and tools.py (what the agent can actually do).
"""

from __future__ import annotations

from config import load_config
from agent import Agent


def main() -> None:
    # 1. Parse config (env vars, CLI flags, a config file... your choice).
    config = load_config()

    # 2. Init the agent with that config.
    agent = Agent(config)

    # 3. Hand control to the agent's interactive loop.
    agent.run()


if __name__ == "__main__":
    main()
