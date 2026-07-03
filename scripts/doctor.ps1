$ErrorActionPreference = "Stop"

Set-Location (Split-Path -Parent $PSScriptRoot)

function Pass($Message) { Write-Host "[ok] $Message" }
function Fail($Message) { throw "[fail] $Message" }

function Require-Command($Name) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        Fail "$Name is not available on PATH"
    }
    Pass "$Name is available"
}

function Get-DotEnvValue($Name) {
    $line = $envLines | Where-Object { $_ -match "^$Name=" } | Select-Object -First 1
    if (-not $line) { return $null }
    return ($line -split "=", 2)[1]
}

function Invoke-McpInitialize($Uri, $HostHeader, $Headers, $Body) {
    $client = [System.Net.Http.HttpClient]::new()
    $request = $null
    try {
        $request = [System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::Post, $Uri)
        if ($HostHeader) {
            $request.Headers.Host = $HostHeader
        }
        foreach ($key in $Headers.Keys) {
            if ($key -ne "Content-Type") {
                [void]$request.Headers.TryAddWithoutValidation($key, [string]$Headers[$key])
            }
        }
        $request.Content = [System.Net.Http.StringContent]::new($Body, [System.Text.Encoding]::UTF8, "application/json")
        return $client.SendAsync($request).GetAwaiter().GetResult()
    }
    finally {
        if ($request) { $request.Dispose() }
        $client.Dispose()
    }
}

Require-Command "uv"
Require-Command "uvx"
Require-Command "spectre"

if (-not (Test-Path ".env")) {
    Fail ".env is missing. Copy .env.example to .env or run .\scripts\run.ps1 once to generate a route secret."
}
Pass ".env exists"

$envLines = Get-Content ".env"
$routeSecretValue = Get-DotEnvValue "MCP_ROUTE_SECRET"
if (-not $routeSecretValue) { Fail "MCP_ROUTE_SECRET is missing from .env" }
if ($routeSecretValue.Length -lt 32 -or $routeSecretValue -like "replace-with-*") {
    Fail "MCP_ROUTE_SECRET must be a real 32+ character value"
}
Pass "MCP_ROUTE_SECRET exists and is long enough; value not printed"

$configuredHost = Get-DotEnvValue "MCP_HOST"
if ($configuredHost -and $configuredHost -ne "127.0.0.1") {
    Fail "MCP_HOST must be 127.0.0.1"
}
Pass "MCP_HOST is localhost-only"

$listener = $null
try {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Parse("127.0.0.1"), 3000)
    $listener.Start()
    Pass "127.0.0.1:3000 can bind"
}
finally {
    if ($listener) { $listener.Stop() }
}

$spectreList = & spectre list 2>&1
if ($LASTEXITCODE -ne 0) { Fail "spectre list failed" }
Pass "spectre list works; output not printed"

$spectreStatus = & spectre status 2>&1
if ($LASTEXITCODE -ne 0) { Fail "spectre status failed" }
Pass "spectre status works; output not printed"

if (-not (($spectreList | Out-String) -match "secondary")) {
    Fail "Spectre account 'secondary' was not found"
}
Pass "Spectre account 'secondary' exists"

uv run pytest -q
if ($LASTEXITCODE -ne 0) { Fail "pytest failed" }
Pass "tests passed, including blocked/allowed tool checks"

$process = $null
try {
    $process = Start-Process -FilePath "uv" -ArgumentList @("run", "python", "-m", "bridge.server") -PassThru -WindowStyle Hidden
    Start-Sleep -Seconds 5
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:3000/health" -Method Get -TimeoutSec 10
    if ($health.status -ne "ok") { Fail "health endpoint did not return ok" }
    Pass "local health endpoint works"

    $headers = @{
        "Origin" = "https://chatgpt.com"
        "Accept" = "application/json, text/event-stream"
        "Content-Type" = "application/json"
        "MCP-Protocol-Version" = "2025-06-18"
    }

    $bearerValue = Get-DotEnvValue "MCP_BEARER_TOKEN"
    if ($bearerValue -and $bearerValue.Length -ge 32) {
        $headers["Authorization"] = "Bearer $bearerValue"
    }

    $body = @{
        jsonrpc = "2.0"
        id = 1
        method = "initialize"
        params = @{
            protocolVersion = "2025-06-18"
            capabilities = @{}
            clientInfo = @{
                name = "spectre-x-chatgpt-bridge-doctor"
                version = "0.1.0"
            }
        }
    } | ConvertTo-Json -Depth 8

    $mcpUrl = "http://127.0.0.1:3000/mcp/$routeSecretValue/"
    $initialize = Invoke-McpInitialize $mcpUrl "127.0.0.1:3000" $headers $body
    if ($initialize.StatusCode -lt 200 -or $initialize.StatusCode -ge 300) {
        Fail "local MCP initialize POST did not return a 2xx response"
    }
    Pass "local MCP initialize accepts ChatGPT Origin and Host; route secret not printed"

    $funnelBaseUrl = $env:FUNNEL_BASE_URL
    if (-not $funnelBaseUrl) {
        $funnelBaseUrl = Get-DotEnvValue "FUNNEL_BASE_URL"
    }
    if ($funnelBaseUrl) {
        $funnelBaseUrl = $funnelBaseUrl.TrimEnd("/")
        $funnelUri = [Uri]$funnelBaseUrl
        $publicMcpUrl = "$funnelBaseUrl/mcp/$routeSecretValue/"
        $publicInitialize = Invoke-McpInitialize $publicMcpUrl $funnelUri.Authority $headers $body
        if ($publicInitialize.StatusCode -lt 200 -or $publicInitialize.StatusCode -ge 300) {
            Fail "public Funnel MCP initialize POST did not return a 2xx response"
        }
        Pass "public Funnel MCP initialize works; route secret not printed"
    }
    else {
        Pass "FUNNEL_BASE_URL not set; skipped public Funnel initialize"
    }
}
finally {
    if ($process -and -not $process.HasExited) {
        Stop-Process -Id $process.Id -Force
        Pass "doctor server process stopped"
    }
}
