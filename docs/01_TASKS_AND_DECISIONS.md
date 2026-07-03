# Spectre X Research - Tasks, Decisions, Potholes, and Full Reproduction Guide

This file is the text source of truth for the Spectre X Research ChatGPT connector project.

It documents:

- every goal
- every decision
- every failed path
- every error
- every command
- every fix
- every security rule
- every reproduction step

This file must be append-only. Do not delete old sections, rewrite history, hide failed paths, or only document the final answer. Failed paths stay documented because they prevent future people from repeating the same mistakes.

Secrets are redacted as:

```text
/mcp/<secret>/
```

The connector was confirmed working in ChatGPT. The connector page showed Spectre X Research, dev mode, no auth, URL accepted, and visible read-only actions including `get_bookmarks`, `get_dm_inbox`, `get_user`, `get_user_tweets`, `search`, `search_users`, and `pool_status`.

---

## 0. Documentation Philosophy

The goal is zero context loss.

A person with no prior context should be able to open this file and understand the project from 0 to 100 percent.

The reader should not need to ask:

- What was the goal?
- Why did we reject the official X API?
- Why did OpenAI Tunnel fail?
- Why did normal Tailscale not work?
- Why did Tailscale Funnel work?
- Why do we need a local bridge?
- Why do we need three PowerShell windows?
- Why do we need a secret route?
- Why did Origin fail?
- Why did Host fail?
- Why does the trailing slash matter?
- How do I reproduce this on a new laptop?
- How do I reproduce this with another ChatGPT account?
- How do I host it later on a real server?

Write future additions in simple explanations, with exact commands and "if this happens, do this" instructions.

---

## 1. What This System Does

This system lets ChatGPT read X/Twitter data through a custom connector by going through Tailscale Funnel, a local read-only MCP bridge, Spectre MCP, and a secondary X account.

Simple version:

```text
ChatGPT can research X/Twitter for us
without using the paid official X API
and without giving ChatGPT direct X cookies.
```

---

## 2. Final Working Architecture

```text
ChatGPT
-> Spectre X Research custom connector
-> Server URL
-> Tailscale Funnel public HTTPS URL
-> local MCP bridge on 127.0.0.1:3000
-> /mcp/<secret>/
-> internal Spectre MCP
-> secondary X account
-> X/Twitter read-only research data
```

ASCII tree:

```text
Spectre X Research System
|-- ChatGPT
|   `-- Custom connector: Spectre X Research
|       |-- Connection type: Server URL
|       |-- Authentication: No Auth
|       `-- URL: https://desktop-fdce9ak.taila47816.ts.net/mcp/<secret>/
|
|-- Public Network
|   `-- Tailscale Funnel
|       |-- Public HTTPS URL
|       `-- Proxies to local 127.0.0.1:3000
|
|-- Local Laptop
|   `-- MCP bridge server
|       |-- Host: 127.0.0.1
|       |-- Port: 3000
|       |-- MCP route: /mcp/<secret>/
|       |-- Read-only tool filter
|       |-- Origin validation
|       |-- Host validation
|       `-- Rate limit
|
|-- Spectre MCP
|   |-- Runs internally through uvx spectre-mcp
|   |-- Uses secondary X account cookies stored by Spectre
|   `-- Provides X/Twitter tools
|
`-- X/Twitter
    `-- Secondary account reads public/account data
```

The connector is confirmed working inside ChatGPT. It shows the app Spectre X Research with no authorization used and read-only actions visible.

---

## 3. Why MCP Streamable HTTP Was Needed

MCP supports multiple transports.

`stdio MCP` means a local process talks through stdin/stdout.

`Streamable HTTP MCP` means a client talks to one HTTP endpoint using POST and GET.

Spectre naturally runs as a stdio MCP server:

```powershell
uvx spectre-mcp
```

ChatGPT custom connector with Server URL needs an HTTP-accessible MCP endpoint.

So we created a bridge:

```text
ChatGPT HTTP MCP request
-> local Streamable HTTP bridge
-> internal Spectre stdio MCP
```

The MCP HTTP transport requires an `Accept` header containing both `application/json` and `text/event-stream`. It also includes security guidance around Origin validation and local binding. We did not remove Origin or Host validation; we fixed allowlists safely.

---

## 4. Why Tailscale Funnel Was Needed

Normal Tailscale private networking is not enough because ChatGPT is not inside the user's tailnet.

Normal private Tailscale:

```text
Private tailnet address
-> reachable only from devices in the tailnet
```

ChatGPT:

```text
Not in the tailnet
-> cannot reach the private Tailscale IP
```

Tailscale Funnel works because it exposes a local service to the wider internet through a public HTTPS URL.

Final decision:

- Use Tailscale Funnel.
- Do not rely on normal private Tailscale alone.

---

## 5. The Three-Window Model

The system requires multiple things running at the same time.

Window 1: Bridge Server

```powershell
.\scripts\run.ps1
```

Job: runs local MCP bridge on `127.0.0.1:3000`.

If closed: ChatGPT cannot talk to Spectre.

Window 2: Tailscale Funnel

```powershell
tailscale funnel 3000
```

Job: exposes localhost:3000 to the public internet over HTTPS.

If closed: ChatGPT cannot reach your laptop.

Window 3: Test / Setup Window

Job: used for `Invoke-RestMethod`, `spectre list`, tests, and debugging.

If closed: no important service stops.

Mental model:

- Window 1 is the engine.
- Window 2 is the public road to the engine.
- Window 3 is the toolbox.

---

## 6. Final Confirmed Working State

Confirmed working:

- Spectre installed.
- Secondary X account active.
- Local bridge server runs on `127.0.0.1:3000`.
- Local health endpoint returns ok.
- Local MCP initialize returns 200.
- Tailscale Funnel exposes local bridge publicly.
- Public health endpoint returns ok.
- Public MCP initialize returns 200.
- ChatGPT connector created successfully.
- ChatGPT can see read-only actions.
- `pool_status` worked.
- `get_user` worked.
- `get_user_tweets` worked.
- `@realsanb` profile lookup worked.

Confirmed `pool_status` result:

- Total accounts: 1
- Active accounts: 1
- Locked accounts: 0
- Error accounts: 0
- Healthy: yes
- Active account: secondary

Confirmed public profile test:

- `@realsanb` bio was read.
- Follower count was read.
- Public profile was accessible.

---

## 7. Rejected Architecture 1 - Official X API MCP

What it was:

Official X API MCP would connect tools to X through X's official API.

Why it was considered:

It was the cleanest official path.

Why it was rejected:

The official X API route was not free enough for this use case. The goal was to build a working, low-cost research workflow.

Final decision:

Reject official X API MCP for now. Use Spectre plus a secondary X account instead.

Important lesson:

Official does not always mean practical for a personal workflow.

---

## 8. Rejected Architecture 2 - OpenAI Secure MCP Tunnel

Attempted architecture:

```text
ChatGPT
-> OpenAI Secure MCP Tunnel
-> local tunnel-client
-> local MCP server
-> Spectre MCP
-> X/Twitter data
```

What worked:

- OpenAI tunnel-client downloaded and ran locally.
- Doctor passed.
- Local tunnel process started.
- MCP stdio path eventually worked after path and wrapper fixes.

What failed:

ChatGPT showed:

```text
No tunnels yet
```

OpenAI Platform showed:

```text
Organizations: Personal
Workspaces: -
```

Meaning:

The Platform tunnel existed, but the ChatGPT workspace could not see it.

Why rejected:

It became an OpenAI account/workspace association problem. The local technical system worked, but ChatGPT could not select the tunnel.

Final decision:

Reject OpenAI Secure Tunnel for this personal setup. Use ChatGPT Server URL plus Tailscale Funnel instead.

Important lesson:

A system can work locally and still fail in ChatGPT if the ChatGPT workspace cannot see the tunnel.

---

## 9. Rejected Architecture 3 - Normal Tailscale

What it was:

Normal Tailscale would expose a private tailnet address.

Why it failed:

ChatGPT is not inside the user's Tailscale tailnet, so ChatGPT cannot reach a private Tailscale IP.

Final decision:

Normal Tailscale alone is not enough. Use Tailscale Funnel.

---

## 10. Rejected Architecture 4 - Raw Spectre Public Exposure

What it was:

Expose Spectre directly.

Why it was rejected:

Spectre exposes many tools. Some can potentially write, post, DM, follow, like, repost, bookmark, delete, schedule, update profile, or mutate account state.

Final decision:

Never expose raw Spectre directly. Expose only a read-only filtered bridge.

---

## 11. Selected Architecture - Read-Only Bridge + Tailscale Funnel

Selected architecture:

```text
ChatGPT
-> Server URL
-> Tailscale Funnel
-> local read-only MCP bridge
-> Spectre MCP
-> secondary X account
```

Why selected:

- Does not require paid official X API.
- Does not require OpenAI Secure Tunnel workspace linking.
- Works with ChatGPT custom connector Server URL.
- Lets us enforce read-only in code.
- Can be run only when needed.
- Can be moved later to another laptop or server.

---

## 12. Security Model

Security is not only prompt-based.

Prompt-based safety is weak:

```text
Please don't write.
```

Code-based safety is stronger:

```text
The bridge does not expose write tools at all.
```

Security layers:

1. Secondary X account: do not use the main account for scraping/research tool access.
2. Read-only tool filter: only expose safe read tools.
3. Secret MCP route: use `/mcp/<secret>/` instead of public `/mcp`.
4. Local bind: server binds to `127.0.0.1`, not `0.0.0.0`.
5. Tailscale Funnel: public HTTPS route to local service.
6. Origin allowlist: allow `https://chatgpt.com` and `https://chat.openai.com`.
7. Host allowlist: allow local hosts and the exact Funnel hostname.
8. Rate limit: stay below aggressive usage.
9. No secrets in logs: never print `auth_token`, `ct0`, `.env`, or full route secret.

---

## 13. Allowed Tools

Allowed idea:

Read-only tools only.

Explicit allowed examples:

```text
list_accounts
pool_status
search
search_users
get_user
get_user_tweets
get_user_tweets_and_replies
get_user_media
get_tweet
get_tweet_replies
get_thread
get_retweeters
get_favoriters
get_similar_posts
get_trends
get_bookmarks
search_bookmarks
get_bookmark_folders
get_bookmark_folder_timeline
get_dm_inbox
get_dm_conversation
search_dm
get_home_timeline
get_notifications
```

General allowed pattern:

```text
get_*
search_*
list_*
pool_status
```

Only allow names matching those patterns if they cannot mutate anything.

Important local decision:

`set_active_account` and `set_auto_rotate` are allowed internally during bridge startup, but they are not exposed to ChatGPT because they mutate Spectre session state.

---

## 14. Blocked Tools

Blocked tools include anything that writes, mutates, deletes, sends, follows, likes, reposts, schedules, or updates account state.

Blocked examples:

```text
post
delete
like
unlike
retweet
unretweet
bookmark_tweet
unbookmark
follow
unfollow
send_dm
block
mute
create
edit
update
schedule
draft
pin
upload
```

Read-only must be enforced by code. Do not rely only on ChatGPT instructions.

---

## 15. Full Prerequisites for a New Laptop

A new laptop needs:

1. Windows PowerShell.
2. Python.
3. `uv`.
4. Tailscale installed.
5. Tailscale logged in.
6. Tailscale Funnel enabled.
7. Chrome or Edge.
8. Secondary X account logged into Chrome/Edge.
9. Spectre installed.
10. Project folder copied or cloned.
11. `.env` created.
12. ChatGPT account with custom connectors.

---

## 16. Important PowerShell Rule

Never copy the PowerShell prompt.

Do not copy this:

```text
(base) PS C:\Users\Lenovo\Music\Startups\X & Twitter Automation\x spectre chatgpt bridge>
```

Only copy the command after the prompt.

Correct:

```powershell
spectre list
```

Wrong:

```powershell
(base) PS C:\Users\Lenovo> spectre list
```

PowerShell will try to run `(base) PS ...` as code and fail.

---

## 17. Clean Project Setup From Zero

Step 1: Open PowerShell.

Step 2: Go to the project folder.

```powershell
cd "C:\Users\Lenovo\Music\Startups\X & Twitter Automation\x spectre chatgpt bridge"
```

Step 3: Install project dependencies.

```powershell
uv sync
```

Step 4: Create `.env`.

```powershell
Copy-Item .env.example .env -Force
notepad .env
```

Step 5: Fill `.env`.

Example shape:

```text
MCP_HOST=127.0.0.1
MCP_PORT=3000
MCP_ROUTE_SECRET=<random-long-secret>
MCP_BEARER_TOKEN=
SPECTRE_ACCOUNT=secondary
MAX_TOOL_CALLS_PER_HOUR=120
LOG_LEVEL=info
ALLOWED_ORIGINS=https://chatgpt.com,https://chat.openai.com
ALLOWED_HOSTS=127.0.0.1,localhost,desktop-fdce9ak.taila47816.ts.net
FUNNEL_BASE_URL=https://desktop-fdce9ak.taila47816.ts.net
```

Step 6: Generate route secret.

```powershell
-join ((48..57 + 65..90 + 97..122) | Get-Random -Count 48 | ForEach-Object {[char]$_})
```

Paste that output into:

```text
MCP_ROUTE_SECRET=
```

Do not paste the real secret into ChatGPT messages or documentation.

---

## 18. Install Spectre From Zero

Run:

```powershell
uv tool install spectre-mcp
```

If `spectre` is not recognized after install:

```powershell
uv tool update-shell
```

Then close PowerShell completely, open a new PowerShell, and test:

```powershell
spectre help
```

Expected:

```text
Spectre CLI - account management and server startup.
Usage:
    spectre add <username> <cookies>
    spectre remove <username>
    spectre list
    spectre status
    spectre serve
    spectre help
```

If this works, Spectre is installed.

---

## 19. Add Secondary X Account Safely

`auth_token` and `ct0` are like passwords.

Never paste them into ChatGPT. Never screenshot them. Never commit them. Only paste them into PowerShell when PowerShell asks.

Steps:

1. Open Chrome or Edge.
2. Log into the secondary X account.
3. Go to `x.com`.
4. Open Developer Tools, usually `F12`.
5. Go to Application tab -> Storage -> Cookies -> `https://x.com`.
6. Copy `auth_token` and `ct0`.
7. In PowerShell, run:

```powershell
$auth = Read-Host "Paste auth_token"
$ct0 = Read-Host "Paste ct0"
spectre add secondary "auth_token=$auth; ct0=$ct0"
$auth = $null
$ct0 = $null
Clear-History
```

Expected:

```text
Account @secondary added to pool.
```

Verify:

```powershell
spectre list
spectre status
```

Expected:

```text
@secondary active
Pool: 1 total, 1 active, 0 locked, 0 error
```

---

## 20. Start Bridge Server

Use Window 1.

```powershell
.\scripts\run.ps1
```

Expected:

```text
connected to Spectre MCP
verified Spectre account and disabled auto-rotate
exposed_tools count=<number>
Uvicorn running on http://127.0.0.1:3000
```

Do not close this window. If it closes, ChatGPT cannot use Spectre.

---

## 21. Test Local Health

Use Window 3.

```powershell
Invoke-RestMethod http://127.0.0.1:3000/health
```

Expected:

```text
status host      port mcp_path_configured
------ ----      ---- -------------------
ok     127.0.0.1 3000 True
```

If this fails, the bridge server is not running. Go back to Window 1 and run `.\scripts\run.ps1`.

---

## 22. Test Local MCP Initialize

Use Window 3.

```powershell
$route = ((Get-Content .env | Where-Object { $_ -match '^MCP_ROUTE_SECRET=' }) -replace '^MCP_ROUTE_SECRET=', '').Trim()
$mcp = "http://127.0.0.1:3000/mcp/$route/"

$body = @'
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "initialize",
  "params": {
    "protocolVersion": "2025-06-18",
    "capabilities": {},
    "clientInfo": {
      "name": "manual-local-test",
      "version": "0.1"
    }
  }
}
'@

$r = Invoke-WebRequest `
  -Uri $mcp `
  -Method POST `
  -ContentType "application/json" `
  -Headers @{
    Accept = "application/json, text/event-stream"
    "MCP-Protocol-Version" = "2025-06-18"
    Origin = "https://chatgpt.com"
  } `
  -Body $body

$r.StatusCode
$r.Headers["Content-Type"]
$r.Content
```

Expected:

```text
200
application/json
"serverInfo":{"name":"spectre-x-chatgpt-bridge"}
```

If you get `Invalid Origin header`, check:

```text
ALLOWED_ORIGINS=https://chatgpt.com,https://chat.openai.com
```

---

## 23. Start Tailscale Funnel

Use Window 2.

```powershell
tailscale funnel 3000
```

Expected:

```text
Available on the internet:

https://desktop-fdce9ak.taila47816.ts.net/
|-- proxy http://127.0.0.1:3000
```

Press `Ctrl+C` to exit.

Do not close this window while expecting ChatGPT to work. If this window closes, ChatGPT cannot reach your local bridge.

---

## 24. Test Public Health

Use Window 3.

```powershell
Invoke-RestMethod https://desktop-fdce9ak.taila47816.ts.net/health
```

Expected:

```text
status ok
```

If local health works but public health fails, Tailscale Funnel is not running or not forwarding correctly. Restart Window 2:

```powershell
tailscale funnel 3000
```

---

## 25. Test Public MCP Initialize

Use Window 3.

```powershell
$route = ((Get-Content .env | Where-Object { $_ -match '^MCP_ROUTE_SECRET=' }) -replace '^MCP_ROUTE_SECRET=', '').Trim()
$mcp = "https://desktop-fdce9ak.taila47816.ts.net/mcp/$route/"

$body = @'
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "initialize",
  "params": {
    "protocolVersion": "2025-06-18",
    "capabilities": {},
    "clientInfo": {
      "name": "manual-public-test",
      "version": "0.1"
    }
  }
}
'@

$r = Invoke-WebRequest `
  -Uri $mcp `
  -Method POST `
  -ContentType "application/json" `
  -Headers @{
    Accept = "application/json, text/event-stream"
    "MCP-Protocol-Version" = "2025-06-18"
    Origin = "https://chatgpt.com"
  } `
  -Body $body

$r.StatusCode
$r.Headers["Content-Type"]
$r.Content
```

Expected:

```text
200
application/json
"serverInfo":{"name":"spectre-x-chatgpt-bridge"}
```

If you get `Invalid Host header`, check:

```text
ALLOWED_HOSTS=127.0.0.1,localhost,desktop-fdce9ak.taila47816.ts.net
```

---

## 26. Create ChatGPT Connector

Go to ChatGPT:

```text
Settings -> Connectors -> Create custom connector
```

Use:

```text
Name: Spectre X Research
Connection: Server URL
Server URL: https://desktop-fdce9ak.taila47816.ts.net/mcp/<secret>/
Authentication: No Auth
Permission: Allow read
```

Important:

Use trailing slash:

```text
/mcp/<secret>/
```

Do not use:

```text
/mcp/<secret>
```

Why:

```text
POST /mcp/<secret> 307 Temporary Redirect
POST /mcp/<secret>/ 200 OK
```

Use the trailing slash to avoid redirect confusion.

---

## 27. First ChatGPT Tool Test

Prompt:

```text
Use Spectre X Research.

Do not search X yet.

Call pool_status only.

Return:
- total accounts
- active accounts
- locked accounts
- error accounts
- whether pool is healthy

Rules:
- Read-only only.
- Do not post.
- Do not like.
- Do not repost.
- Do not follow.
- Do not send DMs.
- Do not bookmark.
- Do not delete.
- Do not update profile.
- Do not schedule.
- Do not create drafts.
- Do not modify anything.
```

Expected:

```text
Total accounts: 1
Active accounts: 1
Locked accounts: 0
Error accounts: 0
Healthy: yes
```

---

## 28. Second ChatGPT Tool Test

Prompt:

```text
Use Spectre X Research.

Read-only mode.

Check public profile @realsanb.

Return:
- display name
- username
- bio
- follower count
- short summary of the account

Do not modify anything.
```

Expected:

ChatGPT returns public profile information. The real test confirmed `@realsanb` profile lookup worked, including bio and follower count.

---

## 29. Pothole - `spectre` Command Not Found

Exact error:

```text
spectre : The term 'spectre' is not recognized...
```

Cause:

Spectre was uninstalled or PATH was not updated.

Fix:

```powershell
uv tool install spectre-mcp
uv tool update-shell
```

Close and reopen PowerShell, then test:

```powershell
spectre help
```

---

## 30. Pothole - Pasted PowerShell Prompt Into PowerShell

Bad paste:

```powershell
(base) PS C:\Users\Lenovo> spectre list
```

PowerShell tries to run `(base) PS ...` as code.

Fix:

Only paste the command:

```powershell
spectre list
```

---

## 31. Pothole - Pasted Old Logs Into PowerShell

Symptoms:

```text
Unexpected token
ParserError
```

Cause:

Terminal output or JSON logs were pasted back into PowerShell.

Fix:

Do not paste logs as commands. Only paste commands.

---

## 32. Pothole - Port 3000 Already Used

Exact error:

```text
[Errno 10048] only one usage of each socket address is normally permitted
```

Meaning:

Something is already running on `127.0.0.1:3000`, usually an old Python bridge server.

Check:

```powershell
Get-NetTCPConnection -LocalPort 3000 -State Listen | Select-Object LocalAddress,LocalPort,OwningProcess
```

Get process:

```powershell
$portProcess = (Get-NetTCPConnection -LocalPort 3000 -State Listen).OwningProcess
Get-Process -Id $portProcess | Select-Object Id,ProcessName,Path
```

Kill if needed:

```powershell
Stop-Process -Id $portProcess -Force
```

If `/health` works while `run.ps1` says the port is used, the server is already running.

---

## 33. Pothole - Doctor Script Stopped Server Before Health Test

Observed:

```text
[ok] doctor server process stopped
Invoke-RestMethod : Unable to connect to the remote server
```

Meaning:

The doctor script stopped its temporary server before testing `/health`.

Fix:

Use manual tests:

- local `/health`
- local MCP initialize
- public `/health`
- public MCP initialize

Manual health:

```powershell
Invoke-RestMethod http://127.0.0.1:3000/health
```

---

## 34. Pothole - Invalid Origin Header

Exact error:

```text
Invalid Origin header
```

Cause:

Bridge rejected:

```text
Origin: https://chatgpt.com
```

Fix:

```text
ALLOWED_ORIGINS=https://chatgpt.com,https://chat.openai.com
```

Important:

Do not disable Origin validation. Allow trusted origins.

Why:

MCP HTTP servers validate Origin to reduce DNS rebinding risk.

---

## 35. Pothole - Invalid Host Header

Exact error:

```text
Invalid Host header
```

Cause:

Bridge rejected:

```text
Host: desktop-fdce9ak.taila47816.ts.net
```

Fix:

```text
ALLOWED_HOSTS=127.0.0.1,localhost,desktop-fdce9ak.taila47816.ts.net
```

Important:

Do not disable Host validation. Allow only local hosts and your exact Funnel hostname.

---

## 36. Pothole - 307 Redirect Without Trailing Slash

Observed:

```text
POST /mcp/<secret> 307 Temporary Redirect
POST /mcp/<secret>/ 200 OK
```

Fix:

Always use trailing slash in ChatGPT:

```text
https://desktop-fdce9ak.taila47816.ts.net/mcp/<secret>/
```

---

## 37. Pothole - ChatGPT Blocked `list_accounts`

Observed:

- `pool_status` worked.
- `list_accounts` was blocked by OpenAI safety checks.

Meaning:

The connector is not broken. ChatGPT may block some account-enumeration-style calls.

Fallback:

- Use `pool_status` for account pool health.
- Use `get_user` for profile checks.

---

## 38. Pothole - Route Secret Exposed

Problem:

The full `/mcp/<secret>/` URL appeared in screenshots/logs.

Risk:

Anyone with the public Funnel URL and route secret could try to call the MCP endpoint while Funnel is running.

Fix:

Rotate `MCP_ROUTE_SECRET`.

Rotation steps:

1. Stop bridge server.
2. Stop Tailscale Funnel.
3. Generate new `MCP_ROUTE_SECRET`.
4. Edit `.env`.
5. Restart bridge server.
6. Restart Tailscale Funnel.
7. Update ChatGPT connector URL.
8. Test `pool_status`.

Generate new secret:

```powershell
-join ((48..57 + 65..90 + 97..122) | Get-Random -Count 48 | ForEach-Object {[char]$_})
```

---

## 39. Another Laptop Checklist

On the new laptop:

1. Install Python.
2. Install `uv`.
3. Install Tailscale.
4. Log into Tailscale.
5. Enable Tailscale Funnel.
6. Install Chrome/Edge.
7. Log into secondary X account.
8. Clone repo or copy project folder.
9. Run `uv sync`.
10. Create `.env`.
11. Generate `MCP_ROUTE_SECRET`.
12. Set `ALLOWED_ORIGINS`.
13. Set `ALLOWED_HOSTS` to the new laptop's Funnel hostname.
14. Install Spectre.
15. Add secondary X cookies to Spectre.
16. Verify `spectre list` and `spectre status`.
17. Start bridge.
18. Start Funnel.
19. Test local health.
20. Test public health.
21. Test public MCP initialize.
22. Create ChatGPT connector.
23. Test `pool_status`.

---

## 40. Another ChatGPT Account Checklist

If using another ChatGPT account:

1. Keep bridge server running.
2. Keep Tailscale Funnel running.
3. Open other ChatGPT account.
4. Go to Settings -> Connectors.
5. Create custom connector.
6. Use Server URL.
7. Use the same Funnel URL:

```text
https://desktop-fdce9ak.taila47816.ts.net/mcp/<secret>/
```

8. Authentication: No Auth.
9. Permission: Allow read.
10. Test `pool_status`.

Important:

The new ChatGPT account does not need X cookies. The X cookies stay local inside Spectre. The new ChatGPT account only gets the MCP Server URL.

---

## 41. Laptop Mode vs Server Mode

Current laptop mode:

```text
ChatGPT
-> Tailscale Funnel
-> laptop localhost:3000
-> bridge
-> Spectre
```

Future server mode:

```text
ChatGPT
-> HTTPS domain
-> reverse proxy
-> server bridge service
-> Spectre
```

Server mode needs:

1. Real domain or stable HTTPS URL.
2. Reverse proxy such as Caddy, Nginx, or Cloudflare.
3. Stronger auth if ChatGPT supports it.
4. Environment variables stored securely.
5. No secrets in repo.
6. `ALLOWED_HOSTS` updated to the domain.
7. `ALLOWED_ORIGINS` still includes ChatGPT.
8. Service manager so bridge restarts automatically.
9. Logs redacted.
10. Rate limits kept.

Do not expose:

- `0.0.0.0` with no protection.
- Raw Spectre.
- Write tools.
- `.env`.
- `auth_token`.
- `ct0`.

---

## 42. Morning Research Routine

1. Open PowerShell Window 1.
2. `cd` into project.
3. Run `.\scripts\run.ps1`.
4. Open PowerShell Window 2.
5. Run `tailscale funnel 3000`.
6. Open ChatGPT.
7. Use Spectre X Research.
8. Run research prompt.
9. Save outputs.
10. Stop Funnel if not needed.

---

## 43. Evening Research Routine

Same as morning:

1. Start bridge.
2. Start Funnel.
3. Use ChatGPT connector.
4. Run evening research prompt.
5. Stop Funnel if done.

---

## 44. Safe Shutdown

Stop Funnel:

Go to Window 2 and press `Ctrl+C`.

Stop bridge:

Go to Window 1 and press `Ctrl+C`.

Check port:

```powershell
Get-NetTCPConnection -LocalPort 3000 -State Listen -ErrorAction SilentlyContinue
```

If nothing prints, port is free.

---

## 45. Hard Never Rules

Never:

1. Never paste `auth_token` into ChatGPT.
2. Never paste `ct0` into ChatGPT.
3. Never expose raw Spectre to the internet.
4. Never expose all Spectre tools.
5. Never expose write tools.
6. Never bind the bridge to `0.0.0.0` for this setup.
7. Never commit `.env`.
8. Never share screenshots with the full MCP URL.
9. Never keep a leaked `MCP_ROUTE_SECRET`.
10. Never use the URL without trailing slash in ChatGPT.
11. Never close the bridge window while expecting ChatGPT to work.
12. Never close the Funnel window while expecting ChatGPT to work.
13. Never copy `(base) PS ...>` into PowerShell.
14. Never paste old logs into PowerShell as commands.

---

## Append-Only Future Session Template

```text
Session YYYY-MM-DD HH:mm - Short Title

1. Goal
What were we trying to do?

2. Starting State
What already worked?

3. Actions Taken
Every command, click, file edit, and test.

4. Decisions Made
Decision:
Why:
Rejected alternatives:
Consequence:

5. Errors / Potholes
Exact error:
Cause:
How we discovered it:
Fix:
How to avoid it next time:

6. Current Working State
What works now?

7. Current Broken / Known Issues
What still needs fixing?

8. Security Notes
Were secrets exposed?
Was MCP_ROUTE_SECRET rotated?
Is Funnel running?
Are write tools blocked?
Are cookies safe?

9. Beginner Reproduction Steps
What should a new person do step by step?

10. Next Tasks
Exact next actions.
```

---

## Current Next Action

Because the route secret appeared in logs/screenshots, rotate `MCP_ROUTE_SECRET` before long-term daily use.

After rotation:

1. Stop bridge.
2. Stop Funnel.
3. Generate new secret.
4. Update `.env`.
5. Restart bridge.
6. Restart Funnel.
7. Update ChatGPT connector URL.
8. Test `pool_status`.
