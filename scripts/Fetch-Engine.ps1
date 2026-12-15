$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$lock = Get-Content -Raw (Join-Path $root 'engine.lock.json') | ConvertFrom-Json
$parent = Join-Path $root 'upstream'
$engine = Join-Path $parent 'openxray-android'
function Invoke-Git {
    & git @args
    if ($LASTEXITCODE -ne 0) { throw "Git failed: $args" }
}
Get-Command git -ErrorAction Stop | Out-Null
if (-not (Test-Path $engine)) {
    New-Item -ItemType Directory -Force $parent | Out-Null
    Invoke-Git clone $lock.repository $engine
}
$remote = (& git -C $engine remote get-url origin)
if ($LASTEXITCODE -ne 0 -or $remote -ne $lock.repository) { throw 'Unexpected engine origin; refusing to modify it.' }
$dirty = & git -C $engine status --porcelain --untracked-files=normal
if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect engine checkout.' }
if ($dirty) { throw 'Engine checkout contains local changes. Preserve them before switching revisions.' }
Invoke-Git -C $engine fetch origin $lock.revision
Invoke-Git -C $engine checkout --detach $lock.revision
Invoke-Git -C $engine submodule update --init --recursive
$actual = & git -C $engine rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $actual -ne $lock.revision) { throw 'Engine revision verification failed.' }
Write-Host "Engine ready at $engine ($actual). Review upstream licenses before distribution."
