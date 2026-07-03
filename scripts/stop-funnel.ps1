$ErrorActionPreference = "Stop"

if (-not (Get-Command "tailscale" -ErrorAction SilentlyContinue)) {
    throw "tailscale is not available on PATH"
}

tailscale funnel --bg=false 3000 off
