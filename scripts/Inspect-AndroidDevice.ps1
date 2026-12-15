param(
    [Parameter(Mandatory=$true)][string]$Serial,
    [string]$Output = "build/device-report.txt"
)
$ErrorActionPreference = 'Stop'
Get-Command adb -ErrorAction Stop | Out-Null
if (Test-Path -LiteralPath $Output) { throw 'Output already exists; choose a fresh report path.' }
function Read-Adb {
    $result = & adb -s $Serial @args
    if ($LASTEXITCODE -ne 0) { throw "ADB query failed: $args" }
    return $result
}
$state = Read-Adb get-state
if ($state -ne 'device') { throw 'Connect and authorize your Android test device.' }
$abi = Read-Adb shell getprop ro.product.cpu.abilist
$sdk = Read-Adb shell getprop ro.build.version.sdk
$page = Read-Adb shell getconf PAGESIZE
$package = Read-Adb shell pm path org.windof.mobile
$proc = & adb -s $Serial shell pidof org.windof.mobile
$running = ($LASTEXITCODE -eq 0 -and $proc)
$parent = Split-Path -Parent $Output
if ($parent) { New-Item -ItemType Directory -Force $parent | Out-Null }
@("ABI: $abi", "Android API: $sdk", "Page size: $page", "Installed package: $package", "Process running: $([bool]$running)", "Campaign boot: not verified") | Set-Content -LiteralPath $Output -Encoding UTF8
Write-Host "Device report saved: $Output"
# No install, launch, file deletion, or automatic log collection.
