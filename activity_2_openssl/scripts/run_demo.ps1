#requires -Version 5.1
[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$script:ActivityRoot = Split-Path -Parent $PSScriptRoot
$script:OpenSsl = (Get-Command openssl -CommandType Application | Select-Object -First 1).Source

. "$PSScriptRoot/Common.ps1"
. "$PSScriptRoot/Pki.ps1"
. "$PSScriptRoot/Session.ps1"
. "$PSScriptRoot/Validation.ps1"

$runId = 'run-{0}-{1}' -f [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ'), [Guid]::NewGuid().ToString('N').Substring(0, 8)
$Run = "runtime/$runId"
$Evidence = "evidence/$runId"
$Controller = "$Run/Controller"
$Exchange = "$Run/exchange"
$Agents = @{
    Agent1 = "$Run/Agent1"
    Agent2 = "$Run/Agent2"
}
$Results = [Collections.Generic.List[object]]::new()
$initialCaDir = $env:SRSI_CA_DIR

Push-Location $script:ActivityRoot
try {
    New-Item -ItemType Directory -Path $Run, $Evidence | Out-Null
    $env:SRSI_CA_DIR = $Controller
    $version = Invoke-OpenSsl @('version')
    Add-Evidence 'environment.txt' $version.Text
    Add-Evidence 'environment.txt' "CLI: $script:OpenSsl"
    Add-Evidence 'environment.txt' "PowerShell: $($PSVersionTable.PSVersion)"
    Add-Evidence 'environment.txt' "UTC: $([DateTime]::UtcNow.ToString('o'))"
    Initialize-Controller
    Register-Agents
    Confirm-PeerCertificates
    Initialize-Session
    Invoke-MessageExperiments
    Invoke-NegativeTests
    Invoke-EcbPatternTest
    Add-Evidence 'run_status.txt' "PASS: $($Results.Count) verificações."
    Write-Host "Evidence: $Evidence"
} catch {
    Add-Evidence 'run_status.txt' "FAIL: $($_.Exception.Message)"
    throw
} finally {
    try {
        Write-ResultFiles
    } finally {
        $env:SRSI_CA_DIR = $initialCaDir
        Pop-Location
    }
}
