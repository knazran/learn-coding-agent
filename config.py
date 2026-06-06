"""Configuration loading.

A coding agent needs to know, at minimum:
  - which model to call
  - how to authenticate with Cloudflare Workers AI (via the AI Gateway)
  - safety limits (e.g. max loop iterations so it can't run forever)

Auth note: we call the Workers AI REST API, routed through the AI Gateway
via the cf-aig-gateway-id header. It authenticates with a Cloudflare API
token (with Workers AI permission). The AI Gateway token is optional —
only needed if your gateway has Authenticated Gateway enabled.

We read everything from environment variables (loaded from a .env file
via python-dotenv). Add CLI flags or a config file later if you want.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass
class Config:
    """All the knobs the agent needs to run."""

    # A Workers AI model slug. Must support function calling for tools to
    # work. Browse the catalog: https://developers.cloudflare.com/workers-ai/models/
    model: str = "@cf/moonshotai/kimi-k2.6"

    # Cloudflare account ID (in the /ai/run URL) and gateway name (sent as
    # the cf-aig-gateway-id header, which routes the call through the gateway).
    cf_account_id: str = ""
    cf_gateway_id: str = ""

    # Cloudflare API token with Workers AI permission — authenticates the
    # actual model call (and is what Workers AI bills against). Required.
    cf_api_token: str = ""

    # AI Gateway token. Optional — only set if your gateway has
    # Authenticated Gateway turned on.
    cf_aig_token: str = ""

    system_prompt: str = "You are a helpful terminal-based coding agent."
    # Cap how many LLM<->tool round-trips happen before we give up.
    max_iterations: int = 25


def load_config() -> Config:
    """Build a Config from environment variables (and a .env file)."""
    load_dotenv()  # populate os.environ from .env if present

    config = Config(
        model=os.environ.get("AGENT_MODEL", Config.model),
        cf_account_id=os.environ.get("CF_ACCOUNT_ID", ""),
        cf_gateway_id=os.environ.get("CF_GATEWAY_ID", ""),
        cf_api_token=os.environ.get("CF_API_TOKEN", ""),
        cf_aig_token=os.environ.get("CF_AIG_TOKEN", ""),  # optional
    )

    missing = [
        name
        for name, value in (
            ("CF_ACCOUNT_ID", config.cf_account_id),
            ("CF_GATEWAY_ID", config.cf_gateway_id),
            ("CF_API_TOKEN", config.cf_api_token),
        )
        if not value
    ]
    if missing:
        raise SystemExit(
            f"Missing required env var(s): {', '.join(missing)}. "
            "Copy .env.example to .env and fill them in."
        )
    return config
