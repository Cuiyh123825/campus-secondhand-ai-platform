[CmdletBinding()]
param(
    [string]$ToolRoot = 'D:\python\Project'
)

$ErrorActionPreference = 'Stop'

$mysqlHome = Join-Path $ToolRoot 'mysql-8.0.46-winx64'
$mysqlAdmin = Join-Path $mysqlHome 'bin\mysqladmin.exe'
$rootConfig = Join-Path $ToolRoot 'data\root.cnf'
$redisHome = Join-Path $ToolRoot 'Redis-x64-5.0.14.1'
$redisCli = Join-Path $redisHome 'redis-cli.exe'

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

function Wait-PortClosed {
    param([int]$Port, [int]$Seconds)
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        if (-not (Test-LocalPort -Port $Port)) { return $true }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

if (Test-LocalPort -Port 6379) {
    if (-not (Test-Path -LiteralPath $redisCli)) {
        throw "Missing Redis CLI: $redisCli"
    }
    & $redisCli -h 127.0.0.1 -p 6379 shutdown | Out-Null
    if (-not (Wait-PortClosed -Port 6379 -Seconds 15)) {
        throw 'Redis did not stop within 15 seconds.'
    }
    Write-Host 'Redis stopped.'
} else {
    Write-Host 'Redis is not running.'
}

if (Test-LocalPort -Port 3306) {
    if (-not (Test-Path -LiteralPath $rootConfig)) {
        throw "Missing MySQL root client config: $rootConfig. Refusing to force-kill mysqld."
    }
    if (-not (Test-Path -LiteralPath $mysqlAdmin)) {
        throw "Missing mysqladmin: $mysqlAdmin"
    }
    & $mysqlAdmin --defaults-extra-file=$rootConfig shutdown
    if ($LASTEXITCODE -ne 0) {
        throw 'mysqladmin shutdown failed.'
    }
    if (-not (Wait-PortClosed -Port 3306 -Seconds 30)) {
        throw 'MySQL did not stop within 30 seconds.'
    }
    Write-Host 'MySQL stopped.'
} else {
    Write-Host 'MySQL is not running.'
}
