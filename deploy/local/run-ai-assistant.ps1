[CmdletBinding()]
param(
    [ValidateSet('demo', 'test')]
    [string]$Environment = 'test'
)

$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$envFile = Join-Path $repoRoot "deploy\env\local\ai-assistant-$Environment.env"
$assistantDir = Join-Path $repoRoot 'ai-assistant'
$python = Join-Path $assistantDir '.venv\Scripts\python.exe'

if (-not (Test-Path -LiteralPath $envFile)) {
    throw "Missing env file: $envFile"
}
if (-not (Test-Path -LiteralPath $python)) {
    throw "Missing Python venv: $python"
}

Get-Content -LiteralPath $envFile | ForEach-Object {
    $line = $_.Trim()
    if (-not $line -or $line.StartsWith('#')) { return }
    $index = $line.IndexOf('=')
    if ($index -lt 1) { throw "Invalid env line (expected NAME=value): $line" }
    $name = $line.Substring(0, $index).Trim()
    $value = $line.Substring($index + 1)
    Set-Item -Path "Env:$name" -Value $value
}

$port = if ($env:APP_PORT) { $env:APP_PORT } else { '8000' }
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'

Write-Host "Starting ai-assistant [$Environment] on port $port with DB $($env:DB_NAME) at $($env:LLM_BASE_URL)"
Set-Location -LiteralPath $assistantDir
& $python -m uvicorn app.main:app --host 127.0.0.1 --port $port
exit $LASTEXITCODE
