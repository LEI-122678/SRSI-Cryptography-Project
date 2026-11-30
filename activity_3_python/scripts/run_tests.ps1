[CmdletBinding()]
param([ValidateSet('all', 'v1', 'v2')][string]$Suite = 'all')

$ErrorActionPreference = 'Stop'
$activity = Split-Path -Parent $PSScriptRoot
$python = Join-Path (Split-Path -Parent $activity) '.venv/Scripts/python.exe'
& $python (Join-Path $activity 'src/run_tests.py') --suite $Suite
exit $LASTEXITCODE
