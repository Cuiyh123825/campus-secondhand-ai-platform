[CmdletBinding()]
param(
    [ValidateSet('all', 'product-list', 'product-search', 'product-detail', 'product-categories', 'notifications', 'ai-guide', 'ai-copywriting', 'ai-price-advice')]
    [string]$Plan = 'all',
    [int]$Threads = 1,
    [int]$Rampup = 1,
    [int]$Duration = 5,
    [string]$HostName = 'localhost',
    [int]$P1Port = 8081,
    [int]$P2Port = 8001,
    [int]$ProductId = 0,
    [string]$Token = '',
    [string]$OutDir = '.tmp\jmeter'
)

# Runs the JMeter plans against the local test instances.
# For a server acceptance run, pass the server host/ports and the intended concurrency.
# The eight read-only plans cover product list/search/detail/categories, notifications,
# and the three AI endpoints. AI and notification endpoints require a market JWT:
# pass -Token or set JMETER_TOKEN.
# The Windows jmeter.bat launcher splits a dotted -Jhost value in some shells;
# use localhost when JMeter runs on the target server. This script keeps localhost default.

$ErrorActionPreference = 'Stop'

$apiRoot = Split-Path -Parent $PSScriptRoot
$repoRoot = Split-Path -Parent $apiRoot
$perfDir = Join-Path $apiRoot 'perf'

$jmeter = $env:JMETER_BIN
if (-not $jmeter -or -not (Test-Path -LiteralPath $jmeter)) {
    $command = Get-Command 'jmeter.bat' -ErrorAction SilentlyContinue
    if ($command) {
        $jmeter = $command.Source
    } elseif (Test-Path -LiteralPath 'D:\python\Project\apache-jmeter-5.6.3\bin\jmeter.bat') {
        $jmeter = 'D:\python\Project\apache-jmeter-5.6.3\bin\jmeter.bat'
    } else {
        throw "JMeter not found. Add the JMeter bin directory to PATH or set JMETER_BIN."
    }
}

$outPath = if ([System.IO.Path]::IsPathRooted($OutDir)) {
    $OutDir
} else {
    Join-Path $repoRoot $OutDir
}
New-Item -ItemType Directory -Force -Path $outPath | Out-Null

if (-not $Token) {
    $Token = $env:JMETER_TOKEN
}

$plans = @(
    @{ Name = 'product-list'; Port = $P1Port },
    @{ Name = 'product-search'; Port = $P1Port },
    @{ Name = 'product-detail'; Port = $P1Port },
    @{ Name = 'product-categories'; Port = $P1Port },
    @{ Name = 'notifications'; Port = $P1Port },
    @{ Name = 'ai-guide'; Port = $P2Port },
    @{ Name = 'ai-copywriting'; Port = $P2Port },
    @{ Name = 'ai-price-advice'; Port = $P2Port }
)
if ($Plan -ne 'all') {
    $plans = @($plans | Where-Object { $_.Name -eq $Plan })
}

$needsProduct = @($plans | Where-Object { $_.Name -eq 'product-detail' }).Count -gt 0
if ($needsProduct -and $ProductId -le 0) {
    try {
        $page = Invoke-RestMethod -Uri "http://${HostName}:$P1Port/api/products?page=1&size=1" -TimeoutSec 10
        $ProductId = [int]$page.data.records[0].id
    } catch {
        throw "No -ProductId supplied and the product-list API could not provide one: $($_.Exception.Message)"
    }
}

foreach ($item in $plans) {
    $jmx = Join-Path $perfDir ($item.Name + '.jmx')
    $result = Join-Path $outPath ($item.Name + '.jtl')
    if (-not (Test-Path -LiteralPath $jmx)) {
        throw "Missing JMeter plan: $jmx"
    }
    if (Test-Path -LiteralPath $result) {
        Remove-Item -LiteralPath $result -Force
    }
    $jmeterArgs = @(
        '-n',
        '-t', $jmx,
        '-l', $result,
        "-Jhost=$HostName",
        "-Jport=$($item.Port)",
        "-Jthreads=$Threads",
        "-Jrampup=$Rampup",
        "-Jduration=$Duration",
        '-Jjmeter.save.saveservice.output_format=csv',
        '-Jjmeter.save.saveservice.print_field_names=true',
        '-Jjmeter.save.saveservice.autoflush=true'
    )
    if ($needsProduct) {
        $jmeterArgs += "-JproductId=$ProductId"
    }
    if ($Token) {
        $jmeterArgs += "-Jtoken=$Token"
    }
    Write-Host "Running $($item.Name): ${HostName}:$($item.Port), threads=$Threads, rampup=$Rampup, duration=$Duration"
    & $jmeter @jmeterArgs
    if ($LASTEXITCODE -ne 0) {
        throw "JMeter failed for $($item.Name)"
    }
}

Write-Host "JMeter results: $outPath"
