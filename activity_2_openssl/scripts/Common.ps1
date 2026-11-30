function Get-LabPath {
    param([string]$Path)
    Join-Path $script:ActivityRoot $Path
}

function Set-LabText {
    param([string]$Path, [AllowEmptyString()][string]$Text)
    [IO.File]::WriteAllText((Get-LabPath $Path), $Text, [Text.UTF8Encoding]::new($false))
}

function Add-Evidence {
    param([string]$File, [string]$Text)
    [IO.File]::AppendAllText((Get-LabPath "$Evidence/$File"), "$Text`r`n", [Text.UTF8Encoding]::new($false))
}

function Invoke-OpenSsl {
    param([string[]]$Arguments, [switch]$AllowFailure)
    $command = 'openssl ' + (($Arguments | ForEach-Object {
        if ($_ -match '\s') { '"' + $_ + '"' } else { $_ }
    }) -join ' ')
    $ErrorActionPreference = 'Continue'
    $PSNativeCommandUseErrorActionPreference = $false
    $lines = & $script:OpenSsl @Arguments 2>&1
    $code = $LASTEXITCODE
    $output = ($lines | ForEach-Object { $_.ToString() }) -join "`n"
    Add-Evidence 'commands.txt' "$command [exit=$code]"
    if ($code -ne 0 -and -not $AllowFailure) {
        throw "OpenSSL failed with exit code $code. See commands.txt for the command."
    }
    [pscustomobject]@{ Code = $code; Text = $output }
}

function Add-Result {
    param([string]$Id, [string]$Objective, [string]$Expected, [string]$Observed, [bool]$Passed, [string]$Source)
    $state = if ($Passed) { 'PASS' } else { 'FAIL' }
    $Results.Add([pscustomobject][ordered]@{
        ID = $Id; Objetivo = $Objective; Esperado = $Expected
        Observado = $Observed; Estado = $state; Evidencia = $Source
    })
    if (-not $Passed) { throw "Validation $Id failed. See validation_results." }
}

function Write-ResultFiles {
    if ($Results.Count -eq 0) { return }
    $Results | Export-Csv -NoTypeInformation -Encoding UTF8 -LiteralPath "$Evidence/validation_results.csv"
    $rows = foreach ($row in $Results) {
        $values = $row.PSObject.Properties.Value | ForEach-Object { $_ -replace '\|', '\|' -replace '[\r\n]+', ' ' }
        '| ' + ($values -join ' | ') + ' |'
    }
    $table = @(
        '# Resultados da execução'
        ''
        '| ID | Objetivo | Esperado | Observado | Estado | Evidência |'
        '| --- | --- | --- | --- | --- | --- |'
    ) + $rows
    Set-LabText "$Evidence/validation_results.md" (($table -join "`r`n") + "`r`n")
}

function Test-SameBytes {
    param([string]$First, [string]$Second)
    $left = [IO.File]::ReadAllBytes((Get-LabPath $First))
    $right = [IO.File]::ReadAllBytes((Get-LabPath $Second))
    try {
        [Collections.StructuralComparisons]::StructuralEqualityComparer.Equals($left, $right)
    } finally {
        [Array]::Clear($left, 0, $left.Length)
        [Array]::Clear($right, 0, $right.Length)
    }
}

function Send-LabFile {
    param([string]$Source, [string]$Route, [string]$Destination)
    Copy-Item -LiteralPath $Source -Destination $Route
    Copy-Item -LiteralPath $Route -Destination $Destination
}

function Get-RootVerifyArguments {
    param([string]$Root, [string]$Certificate, [switch]$SelfSigned)
    'verify', '-x509_strict', '-no-CApath', '-no-CAstore', '-CAfile', $Root
    if ($SelfSigned) { '-check_ss_sig' }
    $Certificate
}
