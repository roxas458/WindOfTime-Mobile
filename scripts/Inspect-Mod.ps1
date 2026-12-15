param([Parameter(Mandatory=$true)][string]$ModRoot)
$ErrorActionPreference = 'Stop'
$root = Get-Item -LiteralPath $ModRoot
if (-not $root.PSIsContainer) { throw 'Specify an installation directory.' }
$files = @(Get-ChildItem -LiteralPath $root.FullName -Recurse -File)
$files | Group-Object Extension | Sort-Object Count -Descending | Select-Object Name,Count | Format-Table -AutoSize
Write-Host 'Potential Windows-specific native dependencies (review only):'
$files | Where-Object { $_.Extension -in '.dll','.exe' } | ForEach-Object { $_.FullName }
Write-Host 'Read-only inventory; no game files were modified.'
