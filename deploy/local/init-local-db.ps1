[CmdletBinding()]
param(
    [string]$ToolRoot = 'D:\python\Project',
    [string]$EnvDir = '',
    [string]$RootConfig = (Join-Path $ToolRoot 'data\root.cnf')
)

$ErrorActionPreference = 'Stop'

if ([string]::IsNullOrWhiteSpace($EnvDir)) {
    $EnvDir = Join-Path $PSScriptRoot '..\env\local'
}

$mysql = Join-Path $ToolRoot 'mysql-8.0.46-winx64\bin\mysql.exe'
$sqlDir = Join-Path $PSScriptRoot '..\sql'
$envFile = Join-Path $EnvDir 'db-accounts.env'
$tempDir = Join-Path $ToolRoot 'data\sql-tmp'

if (-not (Test-Path -LiteralPath $mysql)) { throw "Missing mysql client: $mysql" }
if (-not (Test-Path -LiteralPath $RootConfig)) { throw "Missing MySQL root client config: $RootConfig" }
if (-not (Test-Path -LiteralPath $envFile)) { throw "Missing account env file: $envFile" }

function Read-EnvFile {
    param([string]$Path)
    $values = @{}
    foreach ($line in Get-Content -LiteralPath $Path) {
        $trim = $line.Trim()
        if ($trim -eq '' -or $trim.StartsWith('#')) { continue }
        if ($trim -match '^([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
            $values[$matches[1]] = $matches[2].Trim()
        }
    }
    return $values
}

function Escape-SqlString {
    param([string]$Value)
    return $Value.Replace("'", "''")
}

$env = Read-EnvFile -Path $envFile
$requiredKeys = @(
    'MARKET_DB_USER', 'MARKET_DB_PASSWORD',
    'AI_DB_USER', 'AI_DB_PASSWORD',
    'TEST_DB_USER', 'TEST_DB_PASSWORD'
)
foreach ($key in $requiredKeys) {
    if (-not $env.ContainsKey($key) -or [string]::IsNullOrWhiteSpace($env[$key])) {
        throw "Missing $key in $envFile"
    }
}

$marketUser = Escape-SqlString $env['MARKET_DB_USER']
$marketPassword = Escape-SqlString $env['MARKET_DB_PASSWORD']
$aiUser = Escape-SqlString $env['AI_DB_USER']
$aiPassword = Escape-SqlString $env['AI_DB_PASSWORD']
$testerUser = Escape-SqlString $env['TEST_DB_USER']
$testerPassword = Escape-SqlString $env['TEST_DB_PASSWORD']

New-Item -ItemType Directory -Force -Path $tempDir | Out-Null

try {
    foreach ($name in @('create-databases.sql', 'schema.sql', 'seed-base.sql', 'seed-demo.sql')) {
        $source = Join-Path $sqlDir $name
        if (-not (Test-Path -LiteralPath $source)) { throw "Missing SQL file: $source" }
        Copy-Item -LiteralPath $source -Destination (Join-Path $tempDir $name) -Force
    }

    $grants = @"
SET NAMES utf8mb4;
"@
    foreach ($hostName in @('localhost', '127.0.0.1')) {
        $grants += @"

CREATE USER IF NOT EXISTS '$marketUser'@'$hostName' IDENTIFIED WITH mysql_native_password BY '$marketPassword';
CREATE USER IF NOT EXISTS '$aiUser'@'$hostName' IDENTIFIED WITH mysql_native_password BY '$aiPassword';
CREATE USER IF NOT EXISTS '$testerUser'@'$hostName' IDENTIFIED WITH mysql_native_password BY '$testerPassword';
ALTER USER '$marketUser'@'$hostName' IDENTIFIED WITH mysql_native_password BY '$marketPassword';
ALTER USER '$aiUser'@'$hostName' IDENTIFIED WITH mysql_native_password BY '$aiPassword';
ALTER USER '$testerUser'@'$hostName' IDENTIFIED WITH mysql_native_password BY '$testerPassword';
GRANT ALL PRIVILEGES ON campus_market.* TO '$marketUser'@'$hostName';
GRANT ALL PRIVILEGES ON campus_market_it.* TO '$marketUser'@'$hostName';
GRANT SELECT ON campus_market.product TO '$aiUser'@'$hostName';
GRANT SELECT ON campus_market.category TO '$aiUser'@'$hostName';
GRANT SELECT ON campus_market.sensitive_word TO '$aiUser'@'$hostName';
GRANT SELECT ON campus_market_it.product TO '$aiUser'@'$hostName';
GRANT SELECT ON campus_market_it.category TO '$aiUser'@'$hostName';
GRANT SELECT ON campus_market_it.sensitive_word TO '$aiUser'@'$hostName';
GRANT ALL PRIVILEGES ON campus_market_it.* TO '$testerUser'@'$hostName';
"@
    }
    $grants += "`nFLUSH PRIVILEGES;`n"
    [System.IO.File]::WriteAllText(
        (Join-Path $tempDir 'init-accounts.sql'),
        $grants,
        (New-Object System.Text.UTF8Encoding($false))
    )

    Push-Location -LiteralPath $tempDir
    try {
        & $mysql --defaults-extra-file=$RootConfig --default-character-set=utf8mb4 -e 'source create-databases.sql'
        if ($LASTEXITCODE -ne 0) { throw 'create-databases.sql failed' }

        foreach ($database in @('campus_market', 'campus_market_it')) {
            & $mysql --defaults-extra-file=$RootConfig --default-character-set=utf8mb4 -D $database -e 'source schema.sql'
            if ($LASTEXITCODE -ne 0) { throw "schema.sql failed for $database" }
            & $mysql --defaults-extra-file=$RootConfig --default-character-set=utf8mb4 -D $database -e 'source seed-base.sql'
            if ($LASTEXITCODE -ne 0) { throw "seed-base.sql failed for $database" }
        }
        & $mysql --defaults-extra-file=$RootConfig --default-character-set=utf8mb4 -D 'campus_market' -e 'source seed-demo.sql'
        if ($LASTEXITCODE -ne 0) { throw 'seed-demo.sql failed for campus_market' }
        & $mysql --defaults-extra-file=$RootConfig --default-character-set=utf8mb4 -e 'source init-accounts.sql'
        if ($LASTEXITCODE -ne 0) { throw 'account grant initialization failed' }
    } finally {
        Pop-Location
    }
} finally {
    Remove-Item -Recurse -Force -LiteralPath $tempDir -ErrorAction SilentlyContinue
}

Write-Host 'Local databases, schema, seeds and least-privilege accounts are initialized.'
