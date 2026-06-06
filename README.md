# coding-agent

A minimal terminal-based coding agent, built from first principles to show
how these things actually work. The whole program is three steps:

1. **parse config** — where the model, keys, and limits come from
2. **init agent** — wire up the LLM client + the tools it can call
3. **agent.run()** — start the interactive loop

## The one idea

A coding agent is a loop (in [`agent.py`](agent.py) → `_run_until_settled()`):

```
send conversation + tool schemas to the model
   -> model replies with text and/or tool-call requests
   -> if it asked for tools: run them, append results, loop again
   -> if it just gave text: show it, wait for the next user message
```

Everything else is detail bolted around that loop.

## Project layout

| File            | Responsibility                                        |
| --------------- | ----------------------------------------------------- |
| `main.py`       | Entry point: parse config → init agent → run          |
| `config.py`     | `Config` dataclass + `load_config()`                  |
| `llm.py`        | `LLMClient.complete()` — the one call to the model    |
| `tools.py`      | Tool registry + `read_file`/`write_file`/`run_bash`   |
| `agent.py`      | The agentic loop                                       |

## Setup

```bash
# 1. Create + activate the virtual environment
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure secrets (see below), then run
python main.py
```

## Model: Cloudflare Workers AI via the AI Gateway

This app calls the **Workers AI REST API** (`/ai/run`) and routes every
request **through the AI Gateway** using the `cf-aig-gateway-id` header —
so you get request logs, caching, and cost tracking for free. The call is
a plain HTTP POST (see `llm.py`), equivalent to:

```bash
curl -X POST https://api.cloudflare.com/client/v4/accounts/$CF_ACCOUNT_ID/ai/run \
  --header "Authorization: Bearer $CF_API_TOKEN" \
  --header "cf-aig-gateway-id: $CF_GATEWAY_ID" \
  --header "Content-Type: application/json" \
  --data '{"model": "@cf/moonshotai/kimi-k2.6",
           "input": {"messages": [{"role": "user", "content": "What is Cloudflare?"}]}}'
```

The `cf-aig-gateway-id` header is what makes it traverse the gateway — not
the URL host. Drop that header and you'd be calling Workers AI directly.

### One-time Cloudflare setup

1. **Create a gateway** — dashboard → **AI** → **AI Gateway**. Note its
   name (→ `CF_GATEWAY_ID`, often `default`); your account ID is in the
   URL / sidebar (→ `CF_ACCOUNT_ID`).
2. **Create a Cloudflare API token** with the **Workers AI** permission
   (My Profile → API Tokens, "Workers AI" template) → `CF_API_TOKEN`.
3. *(Optional)* If you turn on **Authenticated Gateway**, also create an
   **AI Gateway token** → `CF_AIG_TOKEN` (sent as `cf-aig-authorization`).
   Leave it blank otherwise.

### Configure the app

Create a `.env` (git-ignored; copy from `.env.example`):

```dotenv
CF_ACCOUNT_ID=your_account_id
CF_GATEWAY_ID=default
CF_API_TOKEN=your_cloudflare_api_token
CF_AIG_TOKEN=            # only if Authenticated Gateway is on
```

**Picking a model:** set `AGENT_MODEL` to any slug from the
[Workers AI catalog](https://developers.cloudflare.com/workers-ai/models/).
For a coding agent it **must support function calling**, or the tools
won't fire.

## What's working vs. stubbed

**Working:** config loading, the Workers-AI LLM client, the agentic loop,
and the REPL. You can hold a real conversation with the model right now.

**Still stubbed** (raise `NotImplementedError` until you fill them in) —
this is what turns it from a chat loop into a *coding* agent:

- `tools.read_file` / `write_file` / `run_bash` — the tool bodies
- `tools.default_registry()` — register those tools with their JSON schemas

Suggested order: implement `read_file` → register it → run it and ask the
agent to read a file → add `write_file` and `run_bash`.
