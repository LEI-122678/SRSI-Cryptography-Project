[CmdletBinding()]
param([ValidateSet('v1', 'v2')][string]$Protocol = 'v2')

$ErrorActionPreference = 'Stop'
$activity = Split-Path -Parent $PSScriptRoot
$python = Join-Path (Split-Path -Parent $activity) '.venv/Scripts/python.exe'
& $python (Join-Path $activity 'src/demo.py') --protocol $Protocol
exit $LASTEXITCODE
