[CmdletBinding()]
param(
    [ValidateSet('normal', 'slow', 'error', 'bad_json', 'disconnect')]
    [string]$Mode = 'normal',
    [double]$Delay = 0,
    [int]$Port = 9000
)

$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$assistantDir = Join-Path $repoRoot 'ai-assistant'
$python = Join-Path $assistantDir '.venv\Scripts\python.exe'

if (-not (Test-Path -LiteralPath $python)) {
    throw "Missing Python venv: $python"
}

$env:STUB_MODE = $Mode
$env:STUB_DELAY = [string]$Delay
$env:STUB_PORT = [string]$Port
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'

Write-Host "Starting stub LLM on port $Port mode=$Mode delay=$Delay"
Set-Location -LiteralPath $assistantDir
& $python -m uvicorn tools.stub_llm:app --host 127.0.0.1 --port $Port
exit $LASTEXITCODE
