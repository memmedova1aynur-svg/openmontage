---
name: freellmapi
description: Set up and use FreeLLMAPI (github.com/tashfeenahmed/freellmapi), an open-source proxy that merges the free tiers of Google, Groq, NVIDIA, OpenRouter and 80+ other providers behind one OpenAI-compatible /v1 endpoint with a single unified key. Use when the user mentions FreeLLMAPI, free LLM APIs, a single key for several free providers, free LLM routing/failover, or wants a free LLM to write scripts, hooks or captions. Also triggers on "pulsuz LLM API", "tək açar", "freellmapi qur".
---

# FreeLLMAPI

One OpenAI-compatible endpoint in front of many free LLM tiers. The router picks a model per request, fails over when a provider is rate-limited, and stores provider keys encrypted (AES-256-GCM).

Source: https://github.com/tashfeenahmed/freellmapi (MIT). The README says it is for **personal experimentation only**. Respect each provider's free-tier terms and say so to the user.

## What the user must supply

- Their **own free API key per provider** (Google AI Studio, Groq, NVIDIA NIM, OpenRouter, ...). Never invent, guess or hard-code keys. Never paste keys into chat; the user enters them on the dashboard's **Keys** page.
- Docker (or Node.js 20+). Without either, the server cannot be run.
- The live model catalog is a paid option ($19/yr); free installs get a monthly snapshot. Mention this only if asked.

## Install

Docker one-liner (creates `~/freellmapi`, generates the encryption key, starts the container). Show the user the script URL first and let them run it, since it pipes to bash:

```bash
curl -fsSL https://freellmapi.co/install.sh | bash
```

Docker Compose alternative:

```bash
git clone https://github.com/tashfeenahmed/freellmapi.git && cd freellmapi
printf "ENCRYPTION_KEY=%s\nPORT=3001\n" "$(openssl rand -hex 32)" > .env
docker compose up -d
```

Local dev (Node 20+): `npm install`, write `.env` with `ENCRYPTION_KEY` (64 hex chars) and `PORT=3001`, then `npm run dev` (UI on :5173) or `npm run build && node server/dist/index.js` (everything on :3001).

Notes:
- By default the container is published on `127.0.0.1` only. For LAN access use `HOST_BIND=0.0.0.0 docker compose up -d`, on trusted networks only (the unified key is the only guard).
- Back up `ENCRYPTION_KEY`. Changing it without `npm run rotate-encryption-key` (run in `server/`) makes every stored provider key undecryptable.
- If providers are unreachable from the container, set `PROXY_URL=socks5h://host.docker.internal:<port>` for a host proxy.

## First run

1. Open http://localhost:3001.
2. **Keys** page: add one key per provider. More providers mean more combined quota.
3. **Fallback Chain**: reorder to taste.
4. Copy the **unified API key** from the Keys page header (looks like `freellmapi-...`).

## Use it

Base URL `http://localhost:3001/v1`, key = the unified key. Any OpenAI client works.

```python
from openai import OpenAI
client = OpenAI(base_url="http://localhost:3001/v1", api_key=UNIFIED_KEY)  # read from env, do not hard-code
resp = client.chat.completions.create(
    model="auto",
    messages=[{"role": "user", "content": "Write a 3-line hook for a coffee Reel."}],
)
print(resp.choices[0].message.content)
```

```bash
curl http://localhost:3001/v1/chat/completions \
  -H "Authorization: Bearer $FREELLMAPI_KEY" -H "Content-Type: application/json" \
  -d '{"model":"auto","messages":[{"role":"user","content":"hi"}]}'
```

Model strings:
- `auto`: follows the active fallback chain.
- `auto:smart`, `auto:fast`, `auto:reliable`, `auto:balanced`, `auto:cheap`: steer one request.
- `auto:<profile>`: route through a named chain (e.g. `auto:coding`).
- Any specific model id from the Models page (e.g. `gemini-2.5-flash`).

Other capabilities: streaming (`stream=True`), tool calling (OpenAI `tools`/`tool_choice`), vision input, embeddings, Anthropic-style clients (bare origin without `/v1`), and `GET /v1/models?execution_status=ready` to list what can serve a request right now. Interactive API docs at `/v1/docs`.

Check which provider answered via the `x-routed-via` response header. Usage and budget: `GET /v1/usage`.

## Coding agents and Claude Code

Point Claude Code at the gateway with the bare origin:

```bash
export ANTHROPIC_BASE_URL="http://localhost:3001"
export ANTHROPIC_AUTH_TOKEN="$FREELLMAPI_KEY"
claude
```

`claude-opus-*`, `claude-sonnet-*` and `claude-haiku-*` ids are mapped to free models on the Keys page. Free models are weaker than Claude, so expect lower quality on hard tasks.

## Troubleshooting

- `429` or `exhausted`: all matching keys are on cooldown. Add more provider keys or wait; it clears itself.
- `needsKey`: no enabled key matches that model. Add a key for its provider.
- Page hangs from another device: the container is bound to localhost (see `HOST_BIND`).
- Check models that work now: `GET /v1/models?execution_status=ready`.

## Using it for video copy (OpenMontage)

Good fits: script drafts, hooks, captions, titles, translation (e.g. Azerbaijani). Keep these rules:
- Free models vary in quality and language skill. Review Azerbaijani text carefully before use.
- Do not send private or sensitive material; free tiers may log or train on prompts.
- Treat this as an optional text helper. OpenMontage production still goes through its pipelines and director skills (see `AGENT_GUIDE.md`).

## Reference

Docs in the repo: `docs/en/install/01-install.md`, `docs/en/api/01-rest-api.md`, `docs/en/clients/01-agent-clients.md`, `docs/en/troubleshooting/`.
