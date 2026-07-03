# spectre-x-chatgpt-bridge

A local read-only MCP Streamable HTTP bridge that lets ChatGPT reach your
secondary X/Twitter account through Spectre MCP while a Tailscale Funnel is
running.

The flow is:

```text
ChatGPT custom connector
-> Tailscale Funnel HTTPS URL
-> localhost-only MCP HTTP wrapper on 127.0.0.1:3000
-> internal stdio MCP client
-> uvx spectre-mcp
-> Spectre account pool
-> secondary X account
```

This project does not use OpenAI Secure MCP Tunnel. That tunnel can work
locally, but the earlier Platform tunnel was not visible to ChatGPT because it
was not associated with a ChatGPT workspace. This version uses Tailscale Funnel
as the public HTTPS edge and keeps Spectre itself private on the local machine.

## Security Model

- The HTTP server binds only to `127.0.0.1`.
- Tailscale Funnel is the only public exposure path, and only while it is
  running.
- The MCP endpoint is not `/mcp`; it is `/mcp/<MCP_ROUTE_SECRET>`.
- Optional Bearer auth is supported with `MCP_BEARER_TOKEN`.
- Spectre is reached internally through `uvx spectre-mcp`.
- The wrapper exposes only filtered read-only tools.
- Write/destructive tool names are blocked in code, not only by instructions.
- Cookies, `auth_token`, `ct0`, OpenAI keys, Tailscale secrets, and session
  tokens must not be stored in this repo or printed in logs.

Two safety choices are deliberate:

- `set_active_account` and `set_auto_rotate` are used internally at startup, but
  are not exposed to ChatGPT because they mutate Spectre session state.
- `get_user_media` is treated as an exact read-only exception. Other media
  upload/create/update-style names remain blocked.

## Install

Install project dependencies:

```powershell
uv sync
```

Install Spectre separately:

```powershell
uv tool install spectre-mcp
```

Add your secondary Spectre account manually outside this repo:

```powershell
spectre add secondary "auth_token=...; ct0=..."
```

Do not put that cookie string in `.env`, README files, scripts, commits, or
logs.

## Configure

Create `.env` from the example:

```powershell
Copy-Item .env.example .env
```

Generate a route secret:

```powershell
-join ((48..57 + 65..90 + 97..122) | Get-Random -Count 48 | ForEach-Object {[char]$_})
```

Put it in `.env` as `MCP_ROUTE_SECRET`. `MCP_BEARER_TOKEN` is optional. If you
use it, make it at least 32 characters.

Required/default values:

```text
MCP_HOST=127.0.0.1
MCP_PORT=3000
MCP_ROUTE_SECRET=<random 32+ chars>
MCP_BEARER_TOKEN=
SPECTRE_ACCOUNT=secondary
MAX_TOOL_CALLS_PER_HOUR=120
LOG_LEVEL=info
ALLOWED_ORIGINS=https://chatgpt.com,https://chat.openai.com
ALLOWED_HOSTS=127.0.0.1,localhost,desktop-fdce9ak.taila47816.ts.net
FUNNEL_BASE_URL=
```

`ALLOWED_ORIGINS` controls MCP Origin validation. The default allows:

```text
https://chatgpt.com
https://chat.openai.com
http://127.0.0.1:3000
http://localhost:3000
```

Missing `Origin` headers are allowed. Any present `Origin` outside that list is
rejected by the MCP transport security layer.

`ALLOWED_HOSTS` controls MCP Host validation. The bridge always allows local
hosts:

```text
127.0.0.1
localhost
```

Local hosts are expanded to allow local port headers such as
`127.0.0.1:3000` and `localhost:3000`. Public Funnel hosts are exact matches,
so add your Funnel hostname explicitly:

```text
ALLOWED_HOSTS=127.0.0.1,localhost,desktop-fdce9ak.taila47816.ts.net
```

Any present `Host` outside the allowlist is rejected by MCP transport security.
Set `FUNNEL_BASE_URL=https://desktop-fdce9ak.taila47816.ts.net` only if you want
`.\scripts\doctor.ps1` to run the optional public initialize check.

## Doctor

Run the local checks:

```powershell
.\scripts\doctor.ps1
```

The doctor checks that `uv`, `uvx`, and `spectre` exist, `.env` is present,
required secret variables are set without printing their values, the account
exists, port `127.0.0.1:3000` can bind, unit tests pass, `/health` works, and a
real local MCP `initialize` POST succeeds with `Origin: https://chatgpt.com`
and `Host: 127.0.0.1:3000`. If `FUNNEL_BASE_URL` is set, it also checks the
public Funnel MCP initialize endpoint without printing the route secret.

## Run

Start the local MCP HTTP server:

```powershell
.\scripts\run.ps1
```

The server starts on:

```text
http://127.0.0.1:3000
```

The MCP endpoint is:

```text
http://127.0.0.1:3000/mcp/<MCP_ROUTE_SECRET>
```

## Start Tailscale Funnel

In another PowerShell window:

```powershell
.\scripts\start-funnel.ps1
```

This runs:

```powershell
tailscale funnel 3000
```

Expected output shape:

```text
https://<machine>.<tailnet>.ts.net
proxy http://127.0.0.1:3000
```

## ChatGPT Custom Connector

Create a custom connector in ChatGPT:

- Connection: Server URL
- Server URL:

```text
https://<machine>.<tailnet>.ts.net/mcp/<MCP_ROUTE_SECRET>
```

- Authentication: No Auth if using only the secret path.
- If API key/Bearer auth is available, use `MCP_BEARER_TOKEN` too.

## Stop Funnel

```powershell
.\scripts\stop-funnel.ps1
```

This runs:

```powershell
tailscale funnel --bg=false 3000 off
```

If your Tailscale version uses a different stop command, run:

```powershell
tailscale funnel --help
```

and use the matching `off` or reset command for port `3000`.

## Rotate Or Delete Secrets

To rotate the MCP route secret:

1. Stop Funnel.
2. Stop the local server.
3. Replace `MCP_ROUTE_SECRET` in `.env`.
4. Restart the server.
5. Restart Funnel.
6. Update the ChatGPT connector URL.

To remove optional Bearer auth, clear `MCP_BEARER_TOKEN` in `.env` and restart
the server. To rotate it, replace the value and update the ChatGPT connector auth
setting.

## Confirm No Write Tools Are Exposed

Run:

```powershell
uv run pytest tests/test_tool_filter.py -q
```

The filter blocks names containing or starting with destructive terms such as
`post`, `delete`, `like`, `retweet`, `follow`, `send_dm`, `block`, `mute`,
`create`, `edit`, `update`, `schedule`, `draft`, `pin`, `upload`, `vote`, and
related variants.

At startup the server asks Spectre for available tools and registers only names
that pass `src/bridge/tool_filter.py`.

## Local Tests

Run all local tests:

```powershell
.\scripts\test-local.ps1
```

Current automated tests cover config validation, localhost binding policy,
secret length policy, tool allow/block filtering, startup tool selection,
Bearer auth gating, and hourly rate limiting. Live Spectre calls such as
`search`, `get_user`, bookmarks, and DMs require your local Spectre account to
be configured and authenticated.

## Full Reproduction Notes

The long-form record lives in:

- `docs/01_TASKS_AND_DECISIONS.md`
- `docs/02_SYSTEM_STATE_MACHINE.puml`

Read those before rebuilding this on a new laptop. They document the final
working architecture, rejected paths, exact PowerShell commands, Origin/Host
fixes, Tailscale Funnel setup, potholes, and the append-only future-session
template.
