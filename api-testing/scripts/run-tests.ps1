[CmdletBinding()]
param(
    [ValidateSet('unit', 'integration', 'all')]
    [string]$Suite = 'all',
    [string]$AllureDir = '.tmp\allure-results'
)

$ErrorActionPreference = 'Stop'

$apiRoot = Split-Path -Parent $PSScriptRoot
$repoRoot = Split-Path -Parent $apiRoot
$python = Join-Path $apiRoot '.venv\Scripts\python.exe'
$envFile = Join-Path $repoRoot 'deploy\env\local\api-testing.env'

if (-not (Test-Path -LiteralPath $python)) {
    throw "Missing venv Python: $python"
}
if (-not (Test-Path -LiteralPath $envFile)) {
    throw "Missing local test env: $envFile. Create it from deploy/env/api-testing.env.example."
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

$env:PYTHONPATH = $apiRoot
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'

$baseTemp = Join-Path $repoRoot '.tmp\pytest-api-testing'
$allurePath = if ([System.IO.Path]::IsPathRooted($AllureDir)) {
    $AllureDir
} else {
    Join-Path $repoRoot $AllureDir
}
New-Item -ItemType Directory -Force -Path $baseTemp | Out-Null
if (Test-Path -LiteralPath $allurePath) {
    $fullAllure = [System.IO.Path]::GetFullPath($allurePath)
    $fullTmp = [System.IO.Path]::GetFullPath((Join-Path $repoRoot '.tmp'))
    if (-not $fullAllure.StartsWith($fullTmp, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to clean AllureDir outside .tmp: $allurePath"
    }
    Remove-Item -LiteralPath $fullAllure -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $allurePath | Out-Null

$pytestIni = Join-Path $apiRoot 'pytest.ini'
$pytestArgs = @(
    '-m', 'pytest',
    '-c', $pytestIni,
    '-p', 'no:cacheprovider',
    '--basetemp', $baseTemp,
    '--alluredir', $allurePath,
    '-ra'
)
switch ($Suite) {
    'unit' { $pytestArgs += 'tests\unit' }
    'integration' { $pytestArgs += 'tests\integration'; $pytestArgs += @('-m', 'integration') }
    'all' { $pytestArgs += 'tests\unit'; $pytestArgs += 'tests\integration' }
}

Push-Location $apiRoot
try {
    & $python @pytestArgs
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
