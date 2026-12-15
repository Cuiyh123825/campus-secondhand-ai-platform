[CmdletBinding()]
param(
    [string]$ToolRoot = 'D:\python\Project'
)

$ErrorActionPreference = 'Stop'

$mysqlHome = Join-Path $ToolRoot 'mysql-8.0.46-winx64'
$mysqld = Join-Path $mysqlHome 'bin\mysqld.exe'
$mysqlData = Join-Path $ToolRoot 'data\mysql'
$mysqlLogDir = Join-Path $ToolRoot 'logs\mysql'
$mysqlLog = Join-Path $mysqlLogDir 'mysql-error.log'
$redisHome = Join-Path $ToolRoot 'Redis-x64-5.0.14.1'
$redisServer = Join-Path $redisHome 'redis-server.exe'
$redisCli = Join-Path $redisHome 'redis-cli.exe'
$redisConf = Join-Path $ToolRoot 'data\redis\redis.conf'

$required = @(
    @{ Path = $mysqld; Name = 'MySQL (mysqld.exe)' },
    @{ Path = $mysqlData; Name = 'MySQL data directory' },
    @{ Path = $redisServer; Name = 'Redis (redis-server.exe)' },
    @{ Path = $redisCli; Name = 'Redis CLI (redis-cli.exe)' },
    @{ Path = $redisConf; Name = 'Redis config' }
)
foreach ($item in $required) {
    if (-not (Test-Path -LiteralPath $item.Path)) {
        throw "Missing $($item.Name): $($item.Path). Complete the M0 tool setup first."
    }
}

New-Item -ItemType Directory -Force -Path $mysqlLogDir, (Split-Path $redisConf -Parent) | Out-Null

function Test-LocalPort {
    param([int]$Port)
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $iar = $client.BeginConnect('127.0.0.1', $Port, $null, $null)
        if (-not $iar.AsyncWaitHandle.WaitOne(500)) { return $false }
        $client.EndConnect($iar)
        return $true
    } catch {
        return $false
    } finally {
        $client.Close()
    }
}

function Wait-LocalPort {
    param([int]$Port, [int]$Seconds)
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-LocalPort -Port $Port) { return $true }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

if (Test-LocalPort -Port 3306) {
    Write-Host 'MySQL port 3306 is already listening; skipping start.'
} else {
    $mysqlArgs = @(
        "--basedir=`"$mysqlHome`"",
        "--datadir=`"$mysqlData`"",
        '--port=3306',
        '--bind-address=127.0.0.1',
        '--mysqlx=0',
        '--character-set-server=utf8mb4',
        '--collation-server=utf8mb4_unicode_ci',
        "--log-error=`"$mysqlLog`"",
        "--pid-file=`"$(Join-Path $mysqlData 'mysqld.pid')`""
    )
    $mysqlProcess = Start-Process -FilePath $mysqld -ArgumentList $mysqlArgs -WindowStyle Hidden -PassThru
    if (-not (Wait-LocalPort -Port 3306 -Seconds 45)) {
        if (Test-Path $mysqlLog) {
            Write-Host 'MySQL log (last 30 lines):'
            Get-Content $mysqlLog -Tail 30
        }
        throw "MySQL did not start listening on 3306 (PID $($mysqlProcess.Id))."
    }
    Write-Host "MySQL started (PID $($mysqlProcess.Id))."
}

if (Test-LocalPort -Port 6379) {
    Write-Host 'Redis port 6379 is already listening; skipping start.'
} else {
    $redisProcess = Start-Process -FilePath $redisServer -ArgumentList @("`"$redisConf`"") -WindowStyle Hidden -PassThru
    if (-not (Wait-LocalPort -Port 6379 -Seconds 15)) {
        throw "Redis did not start listening on 6379 (PID $($redisProcess.Id))."
    }
    $pong = & $redisCli -h 127.0.0.1 -p 6379 ping
    if ($LASTEXITCODE -ne 0 -or $pong -notmatch 'PONG') {
        throw 'Redis started but did not answer PING.'
    }
    Write-Host "Redis started (PID $($redisProcess.Id), PING $pong)."
}

Write-Host ''
Write-Host 'Local infrastructure is running:'
Write-Host '  MySQL  : 127.0.0.1:3306'
Write-Host '  Redis  : 127.0.0.1:6379'
Write-Host 'Next: start the Spring Boot and FastAPI apps with the test env files.'
