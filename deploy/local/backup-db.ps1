[CmdletBinding()]
param(
    [string]$ToolRoot = 'D:\python\Project',
    [string]$RootConfig = '',
    [string]$Database = 'campus_market',
    [string]$OutputDir = '',
    [string]$Label = ''
)

$ErrorActionPreference = 'Stop'

if ([string]::IsNullOrWhiteSpace($RootConfig)) {
    $RootConfig = Join-Path $ToolRoot 'data\root.cnf'
}
if ([string]::IsNullOrWhiteSpace($OutputDir)) {
    $OutputDir = Join-Path $PSScriptRoot 'backups'
}

$mysqldump = Join-Path $ToolRoot 'mysql-8.0.46-winx64\bin\mysqldump.exe'
if (-not (Test-Path -LiteralPath $mysqldump)) { throw "Missing mysqldump: $mysqldump" }
if (-not (Test-Path -LiteralPath $RootConfig)) { throw "Missing MySQL root client config: $RootConfig" }
if ($Database -notmatch '^[A-Za-z0-9_]+$') { throw "Invalid database name: $Database" }

New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$suffix = ''
if (-not [string]::IsNullOrWhiteSpace($Label)) {
    $safeLabel = [regex]::Replace($Label, '[^A-Za-z0-9_-]', '-')
    $suffix = "-$safeLabel"
}
$outputFile = Join-Path $OutputDir "$Database-$stamp$suffix.sql"

# --add-drop-database makes the dump a full logical restore unit: restoring it
# recreates the database from the backup instead of leaving unrelated tables.
$arguments = @(
    "--defaults-extra-file=$RootConfig",
    '--default-character-set=utf8mb4',
    '--single-transaction',
    '--routines',
    '--triggers',
    '--events',
    '--hex-blob',
    '--add-drop-database',
    '--databases',
    $Database,
    "--result-file=$outputFile"
)

& $mysqldump @arguments
if ($LASTEXITCODE -ne 0) { throw "mysqldump failed for $Database (exit $LASTEXITCODE)" }
if (-not (Test-Path -LiteralPath $outputFile)) { throw "Backup file was not created: $outputFile" }
if ((Get-Item -LiteralPath $outputFile).Length -le 0) { throw "Backup file is empty: $outputFile" }

Write-Host "Database backup created: $outputFile"
