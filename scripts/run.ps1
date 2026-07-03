$ErrorActionPreference = "Stop"

Set-Location (Split-Path -Parent $PSScriptRoot)

if (-not (Test-Path ".env")) {
    $routeSecret = -join ((48..57 + 65..90 + 97..122) | Get-Random -Count 48 | ForEach-Object {[char]$_})
    Copy-Item ".env.example" ".env"
    $content = Get-Content ".env" -Raw
    $content = $content -replace "replace-with-random-32-plus-character-secret", $routeSecret
    Set-Content ".env" $content -NoNewline
    Write-Host "Created .env with a generated MCP_ROUTE_SECRET. Secret value not printed."
}

uv run python -m bridge.server
