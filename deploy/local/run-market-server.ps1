[CmdletBinding()]
param(
    [ValidateSet('demo', 'test')]
    [string]$Environment = 'test'
)

$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$envFile = Join-Path $repoRoot "deploy\env\local\market-server-$Environment.env"
$jar = Join-Path $repoRoot 'market-server\target\market-server-0.1.0-SNAPSHOT.jar'

if (-not (Test-Path -LiteralPath $envFile)) {
    throw "Missing env file: $envFile"
}
if (-not (Test-Path -LiteralPath $jar)) {
    throw "Missing jar: $jar. Run 'mvn package -DskipTests' in market-server first."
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

$java = if ($env:JAVA_HOME) { Join-Path $env:JAVA_HOME 'bin\java.exe' } else { 'java' }
if ($env:JAVA_HOME -and -not (Test-Path -LiteralPath $java)) {
    throw "JAVA_HOME does not contain bin\java.exe: $env:JAVA_HOME"
}

Write-Host "Starting market-server [$Environment] on port $($env:SERVER_PORT) with DB $($env:DB_URL)"
Set-Location -LiteralPath $repoRoot
& $java -jar $jar
exit $LASTEXITCODE
