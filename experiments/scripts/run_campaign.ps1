[CmdletBinding()]
param([string]$FigurePython)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$python = Join-Path $root '.venv/Scripts/python.exe'
if (-not $FigurePython) { $FigurePython = $python }
Push-Location $root
try {
    $run = & $python experiments/scripts/campaign.py
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $python experiments/scripts/process_results.py $run
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $FigurePython experiments/scripts/figures.py $run
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $python experiments/scripts/audit_run.py $run
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $python experiments/scripts/regression.py $run
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
