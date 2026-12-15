[CmdletBinding()]
param(
    [string]$ToolRoot = 'D:\python\Project'
)

$ErrorActionPreference = 'Stop'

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

$checks = @(
    @{ Name = 'MySQL 127.0.0.1:3306'; Up = (Test-LocalPort -Port 3306) },
    @{ Name = 'Redis 127.0.0.1:6379'; Up = (Test-LocalPort -Port 6379) }
)
foreach ($check in $checks) {
    $state = if ($check.Up) { 'UP' } else { 'DOWN' }
    Write-Host ("{0,-24} {1}" -f $check.Name, $state)
}

$tools = @(
    @{ Name = 'mysqld'; Path = (Join-Path $ToolRoot 'mysql-8.0.46-winx64\bin\mysqld.exe') },
    @{ Name = 'redis-server'; Path = (Join-Path $ToolRoot 'Redis-x64-5.0.14.1\redis-server.exe') },
    @{ Name = 'jmeter'; Path = (Join-Path $ToolRoot 'apache-jmeter-5.6.3\bin\jmeter.bat') },
    @{ Name = 'allure'; Path = (Join-Path $ToolRoot 'allure-2.32.0\bin\allure.bat') }
)
foreach ($tool in $tools) {
    $state = if (Test-Path -LiteralPath $tool.Path) { 'FOUND' } else { 'MISSING' }
    Write-Host ("{0,-24} {1}" -f $tool.Name, $state)
}
