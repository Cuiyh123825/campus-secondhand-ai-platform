[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$BackupFile,
    [string]$ToolRoot = 'D:\python\Project',
    [string]$RootConfig = '',
    [switch]$Force
)

$ErrorActionPreference = 'Stop'

if ([string]::IsNullOrWhiteSpace($RootConfig)) {
    $RootConfig = Join-Path $ToolRoot 'data\root.cnf'
}

$mysql = Join-Path $ToolRoot 'mysql-8.0.46-winx64\bin\mysql.exe'
if (-not (Test-Path -LiteralPath $mysql)) { throw "Missing mysql client: $mysql" }
if (-not (Test-Path -LiteralPath $RootConfig)) { throw "Missing MySQL root client config: $RootConfig" }
if (-not (Test-Path -LiteralPath $BackupFile -PathType Leaf)) { throw "Backup file not found: $BackupFile" }

$resolvedBackup = (Resolve-Path -LiteralPath $BackupFile).Path
if ([System.IO.Path]::GetExtension($resolvedBackup) -ne '.sql') {
    throw "Backup file must be a .sql file: $resolvedBackup"
}

# Only accept full logical backups produced by backup-db.ps1. They carry
# DROP DATABASE/CREATE DATABASE and cannot be mistaken for an incremental file.
$header = Get-Content -LiteralPath $resolvedBackup -TotalCount 120 -ErrorAction Stop | Out-String
if ($header -notmatch 'DROP DATABASE' -or $header -notmatch 'CREATE DATABASE') {
    throw "Backup does not look like a full database dump (DROP DATABASE + CREATE DATABASE missing in header): $resolvedBackup"
}

if (-not $Force) {
    throw 'Restore drops and recreates the database(s) named in the backup. Stop the applications first and re-run with -Force.'
}

Write-Host "Restoring database(s) from: $resolvedBackup"
$backupDir = Split-Path -Parent $resolvedBackup
$backupName = Split-Path -Leaf $resolvedBackup
Push-Location -LiteralPath $backupDir
try {
    # Use the client's source command instead of a PowerShell pipeline so the
    # dump's UTF-8 bytes are not re-encoded while being fed to mysql.
    & $mysql "--defaults-extra-file=$RootConfig" --default-character-set=utf8mb4 -e "source $backupName"
    if ($LASTEXITCODE -ne 0) { throw "mysql restore failed (exit $LASTEXITCODE)" }
} finally {
    Pop-Location
}

Write-Host 'Database restore completed. Start the applications and run their health checks.'
