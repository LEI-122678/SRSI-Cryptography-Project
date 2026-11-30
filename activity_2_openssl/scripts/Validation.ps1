function Write-TamperedSignature {
    param([string]$Command, [string]$Source, [string]$DerFile, [string]$PemFile, [string]$Label)
    $null = Invoke-OpenSsl @($Command, '-in', $Source, '-outform', 'DER', '-out', $DerFile)
    $bytes = [IO.File]::ReadAllBytes((Get-LabPath $DerFile))
    # These X.509 and PKCS#10 encodings end in the signature BIT STRING.
    $bytes[$bytes.Length - 1] = $bytes[$bytes.Length - 1] -bxor 1
    $body = [Convert]::ToBase64String($bytes, [Base64FormattingOptions]::InsertLineBreaks)
    Set-LabText $PemFile "-----BEGIN $Label-----`r`n$body`r`n-----END $Label-----`r`n"
}

function Invoke-NegativeTests {
    $one = $Agents.Agent1
    $two = $Agents.Agent2
    $fixtures = "$Run/validation"
    $root = "$two/certs/controller.crt"
    New-Item -ItemType Directory -Path "$fixtures/private" | Out-Null

    $wrongPass = "$fixtures/private/wrong-passphrase.txt"
    $null = Invoke-OpenSsl @('rand', '-hex', '-out', $wrongPass, '32')
    $key = "$Controller/private/controller.key"
    $wrong = Invoke-OpenSsl @('pkey', '-in', $key, '-passin', "file:$wrongPass", '-check', '-noout') -AllowFailure
    $observed = "pkey exit=$($wrong.Code); desbloqueio rejeitado: $($wrong.Code -ne 0)"
    Add-Evidence 'negative_tests.txt' "N01 $observed"
    Add-Result 'N01' 'Password incorreta' 'OpenSSL rejeita a abertura da chave' $observed ($wrong.Code -ne 0) 'negative_tests.txt; commands.txt'

    $otherKey = "$fixtures/private/other-ca.key"
    $otherPass = "$fixtures/private/other-passphrase.txt"
    $otherRoot = "$fixtures/other-ca.crt"
    $otherLeaf = "$fixtures/other-agent.crt"
    New-EncryptedKey $otherKey $otherPass
    $null = Invoke-OpenSsl @('req', '-config', 'openssl.cnf', '-new', '-x509', '-key', $otherKey, '-passin', "file:$otherPass",
        '-subj', '/CN=OtherLabCA', '-set_serial', '0x2000', '-days', '1825', '-sha256', '-extensions', 'controller_ca_extensions', '-out', $otherRoot)
    $null = Invoke-OpenSsl @('x509', '-req', '-in', "$one/Agent1.csr", '-CA', $otherRoot, '-CAkey', $otherKey,
        '-passin', "file:$otherPass", '-set_serial', '0x2001', '-days', '365', '-sha256', '-extfile', 'openssl.cnf',
        '-extensions', 'agent_cert', '-out', $otherLeaf)
    $control = Invoke-OpenSsl (Get-RootVerifyArguments $otherRoot $otherLeaf)
    $foreign = Invoke-OpenSsl (Get-RootVerifyArguments $root $otherLeaf) -AllowFailure
    $observed = "Com a própria raiz exit=$($control.Code); com a raiz do Controller exit=$($foreign.Code)"
    Add-Evidence 'negative_tests.txt' "N02 $observed; $($foreign.Text)"
    Add-Result 'N02' 'Certificado emitido por outra CA' 'Válido com a sua CA e rejeitado pelo Controller' $observed ($foreign.Code -ne 0 -and $foreign.Text -match 'unable to get local issuer certificate') 'negative_tests.txt'

    $badCert = "$fixtures/tampered-agent.crt"
    Write-TamperedSignature 'x509' "$two/inbox/Agent1.crt" "$fixtures/agent.der" $badCert 'CERTIFICATE'
    $parsed = Invoke-OpenSsl @('x509', '-in', $badCert, '-noout', '-subject')
    $rejected = Invoke-OpenSsl (Get-RootVerifyArguments $root $badCert) -AllowFailure
    $observed = "Leitura exit=$($parsed.Code); verificação da assinatura exit=$($rejected.Code)"
    Add-Evidence 'negative_tests.txt' "N03 $observed; $($rejected.Text)"
    Add-Result 'N03' 'Certificado com assinatura adulterada' 'Interpretação possível e assinatura rejeitada' $observed ($rejected.Code -ne 0 -and $rejected.Text -match 'certificate signature failure') 'negative_tests.txt'

    $badCsr = "$fixtures/tampered-agent.csr"
    Write-TamperedSignature 'req' "$Controller/inbox/Agent1.csr" "$fixtures/request.der" $badCsr 'CERTIFICATE REQUEST'
    $parsed = Invoke-OpenSsl @('req', '-in', $badCsr, '-noout', '-subject')
    $rejected = Invoke-OpenSsl @('req', '-in', $badCsr, '-noout', '-verify') -AllowFailure
    $observed = "Leitura exit=$($parsed.Code); verificação da assinatura exit=$($rejected.Code)"
    Add-Evidence 'negative_tests.txt' "N04 $observed; $($rejected.Text)"
    Add-Result 'N04' 'CSR com assinatura adulterada' 'Interpretação possível e assinatura rejeitada' $observed ($rejected.Code -ne 0 -and $rejected.Text -match 'verify failure') 'negative_tests.txt'

    $candidate = "$fixtures/private/wrong-session.key"
    $rejected = Invoke-OpenSsl @('pkeyutl', '-decrypt', '-inkey', $otherKey, '-passin', "file:$otherPass",
        '-pkeyopt', 'rsa_padding_mode:pkcs1', '-in', "$two/inbox/session.key.enc", '-out', $candidate) -AllowFailure
    $hasOutput = (Test-Path -LiteralPath $candidate -PathType Leaf) -and (Get-Item -LiteralPath $candidate).Length -gt 0
    $equal = $hasOutput -and (Test-SameBytes $candidate "$two/private/session.key")
    $observed = "pkeyutl exit=$($rejected.Code); saída não vazia: $hasOutput; coincide com o segredo: $equal"
    Add-Evidence 'negative_tests.txt' "N05 $observed"
    Add-Result 'N05' 'Recuperação RSA com chave privada incorreta' 'Sem recuperação do segredo original' $observed (-not $equal) 'negative_tests.txt'
}

function Invoke-EcbPatternTest {
    $one = $Agents.Agent1
    $original = "$one/messages/original/ecb-pattern.txt"
    $binary = "$one/messages/binary/ecb-pattern.enc"
    Set-LabText $original ('0123456789ABCDEF' * 3)
    Invoke-LabAes "$one/private/session.key" $original $binary
    $bytes = [IO.File]::ReadAllBytes((Get-LabPath $binary))
    $b1 = [Convert]::ToBase64String($bytes, 0, 16)
    $b2 = [Convert]::ToBase64String($bytes, 16, 16)
    $b3 = [Convert]::ToBase64String($bytes, 32, 16)
    $b4 = [Convert]::ToBase64String($bytes, 48, 16)
    $repeats = $b1 -ceq $b2 -and $b2 -ceq $b3
    $differentPadding = $b3 -cne $b4
    $observed = "48 bytes de entrada; $($bytes.Length) cifrados; três primeiros blocos iguais: $repeats; bloco de padding distinto: $differentPadding"
    Add-Evidence 'ecb_pattern.txt' $observed
    Add-Result 'ECB01' 'Padrões visíveis em AES-ECB' 'Três blocos iguais de 16 bytes geram três blocos cifrados iguais' $observed ($repeats -and $differentPadding) 'ecb_pattern.txt'
}
