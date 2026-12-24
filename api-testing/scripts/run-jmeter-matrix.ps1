[CmdletBinding()]
param(
    [string]$ThreadLevels = '5,10,20',
    [string]$Plans = '',
    [int]$Duration = 30,
    [int]$Rampup = 5,
    [string]$HostName = 'localhost',
    [int]$P1Port = 8081,
    [int]$P2Port = 8001,
    [string]$OutRoot = 'docs\metrics\artifacts\jmeter',
    [string]$Token = '',
    [int]$ProductId = 0,
    [string]$EnvFile = 'deploy\env\local\market-server-test.env'
)

# Runs the selected read-only JMeter plans at each thread level (default 8 x 3 = 24 runs).
# -Plans accepts a comma-separated subset, e.g. product-list,product-search for cache comparison.
# A market JWT is required for the notification and AI endpoints. If -Token is not
# supplied, the local test env's admin account is used to log in. Outputs:
#   <OutRoot>/<plan>-threads-<n>.jtl
#   <OutRoot>/jmeter-baseline.csv
#   <OutRoot>/jmeter-baseline.json

$ErrorActionPreference = 'Stop'

# powershell.exe -File passes an argument list as one string; parse explicitly so
# "-ThreadLevels 5,10,20" cannot collapse into "51020".
$levels = @($ThreadLevels -split '[,\s]+' | Where-Object { $_ } | ForEach-Object { [int]$_ })
if ($levels.Count -eq 0) {
    throw 'ThreadLevels must contain at least one thread count.'
}

$apiRoot = Split-Path -Parent $PSScriptRoot
$repoRoot = Split-Path -Parent $apiRoot
$runner = Join-Path $PSScriptRoot 'run-jmeter.ps1'

if (-not $Token) {
    $envPath = if ([System.IO.Path]::IsPathRooted($EnvFile)) { $EnvFile } else { Join-Path $repoRoot $EnvFile }
    if (Test-Path -LiteralPath $envPath) {
        $settings = @{}
        foreach ($line in Get-Content -LiteralPath $envPath) {
            if ($line -match '^[ \t]*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
                $settings[$matches[1]] = $matches[2].Trim()
            }
        }
        $username = $settings['ADMIN_USERNAME']
        $password = $settings['ADMIN_PASSWORD']
        if ($username -and $password) {
            $body = @{ username = $username; password = $password } | ConvertTo-Json
            $login = Invoke-RestMethod -Uri "http://${HostName}:$P1Port/api/auth/login" -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 15
            $Token = $login.data.token
        }
    }
}
if (-not $Token) {
    throw 'No token. Pass -Token or ensure the test env admin login is available.'
}

if ($ProductId -le 0) {
    $page = Invoke-RestMethod -Uri "http://${HostName}:$P1Port/api/products?page=1&size=1" -TimeoutSec 15
    $ProductId = [int]$page.data.records[0].id
}

$out = if ([System.IO.Path]::IsPathRooted($OutRoot)) { $OutRoot } else { Join-Path $repoRoot $OutRoot }
New-Item -ItemType Directory -Force -Path $out | Out-Null
$allPlans = @('product-list', 'product-search', 'product-detail', 'product-categories', 'notifications', 'ai-guide', 'ai-copywriting', 'ai-price-advice')
$planList = @($allPlans)
if ($Plans) {
    $selected = @($Plans -split '[,\s]+' | Where-Object { $_ })
    $unknown = @($selected | Where-Object { $_ -notin $allPlans })
    if ($unknown.Count -gt 0) {
        throw "Unknown JMeter plan(s): $($unknown -join ', ')"
    }
    $planList = @($allPlans | Where-Object { $_ -in $selected })
}
$rows = @()

foreach ($plan in $planList) {
    foreach ($threads in $levels) {
        $runDir = Join-Path $out "$plan-threads-$threads"
        New-Item -ItemType Directory -Force -Path $runDir | Out-Null
        & $runner -Plan $plan -Threads $threads -Rampup $Rampup -Duration $Duration -HostName $HostName -P1Port $P1Port -P2Port $P2Port -ProductId $ProductId -Token $Token -OutDir $runDir
        if ($LASTEXITCODE -ne 0) {
            throw "JMeter matrix run failed for $plan at threads=$threads"
        }
        $jtl = Join-Path $runDir ($plan + '.jtl')
        $samples = @(Import-Csv -LiteralPath $jtl)
        $ok = @($samples | Where-Object { $_.success -eq 'true' })
        $latencies = @($samples | ForEach-Object { [double]$_.elapsed } | Sort-Object)
        $n = $samples.Count
        if ($n -gt 0) {
            $p95Index = [Math]::Min($n - 1, [Math]::Max(0, [int][Math]::Ceiling(0.95 * $n) - 1))
            $p99Index = [Math]::Min($n - 1, [Math]::Max(0, [int][Math]::Ceiling(0.99 * $n) - 1))
            $start = ($samples | ForEach-Object { [double]$_.timeStamp } | Measure-Object -Minimum).Minimum
            $end = ($samples | ForEach-Object { [double]$_.timeStamp + [double]$_.elapsed } | Measure-Object -Maximum).Maximum
            $seconds = [Math]::Max(0.001, ($end - $start) / 1000.0)
            $rows += [pscustomobject]@{
                plan = $plan
                threads = $threads
                durationSeconds = $Duration
                samples = $n
                errors = $n - $ok.Count
                errorRate = [Math]::Round(100.0 * ($n - $ok.Count) / $n, 3)
                throughputPerSecond = [Math]::Round($n / $seconds, 3)
                meanMs = [Math]::Round(($latencies | Measure-Object -Average).Average, 2)
                p95Ms = [Math]::Round($latencies[$p95Index], 2)
                p99Ms = [Math]::Round($latencies[$p99Index], 2)
            }
        }
    }
}

$csv = Join-Path $out 'jmeter-baseline.csv'
$json = Join-Path $out 'jmeter-baseline.json'
$rows | Export-Csv -LiteralPath $csv -NoTypeInformation -Encoding UTF8
$rows | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $json -Encoding UTF8
Write-Host "JMeter matrix complete: $($rows.Count) runs"
Write-Host "CSV: $csv"
Write-Host "JSON: $json"
