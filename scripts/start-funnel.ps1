$ErrorActionPreference = "Stop"

Set-Location (Split-Path -Parent $PSScriptRoot)

if (-not (Get-Command "tailscale" -ErrorAction SilentlyContinue)) {
    throw "tailscale is not available on PATH"
}

tailscale funnel 3000
