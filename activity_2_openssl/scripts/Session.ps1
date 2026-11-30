function Initialize-AesBridge {
    if ('Srsi.OpenSslAes' -as [type]) { return }
    $major = [regex]::Match($version.Text, '^OpenSSL (\d+)\.').Groups[1].Value
    $architecture = if ([Environment]::Is64BitProcess) { '-x64' } else { '' }
    $bin = Split-Path -Parent $script:OpenSsl
    $library = Join-Path $bin "libcrypto-$major$architecture.dll"
    if (-not (Test-Path -LiteralPath $library -PathType Leaf)) {
        throw 'The libcrypto DLL matching the OpenSSL CLI and PowerShell architecture was not found.'
    }
    $source = [IO.File]::ReadAllText((Get-LabPath 'scripts/OpenSslAes.cs'))
    Add-Type -TypeDefinition $source.Replace('__LIBCRYPTO_PATH__', $library.Replace('"', '""')) -Language CSharp
    Add-Evidence 'environment.txt' "EVP: $library"
}

function Invoke-LabAes {
    param([string]$KeyFile, [string]$Source, [string]$Destination, [switch]$Decrypt)
    $operation = if ($Decrypt) { 'decrypt' } else { 'encrypt' }
    [Srsi.OpenSslAes]::Transform((Get-LabPath $KeyFile), (Get-LabPath $Source), (Get-LabPath $Destination), -not $Decrypt)
    Add-Evidence 'commands.txt' "libcrypto EVP_aes_128_ecb $operation $Source -> $Destination [return=1]"
}

function Initialize-Session {
    $one = $Agents.Agent1
    $two = $Agents.Agent2
    $hexFile = "$one/private/session.key"
    $peerKey = "$one/inbox/Agent2.pub"
    $null = Invoke-OpenSsl @('rand', '-hex', '-out', $hexFile, '16')
    $hex = [IO.File]::ReadAllText((Get-LabPath $hexFile), [Text.Encoding]::ASCII).Trim()
    if ($hex -cnotmatch '^[0-9a-f]{32}$') { throw 'Invalid encoding of the generated session key.' }
    Set-LabText $hexFile $hex
    $null = Invoke-OpenSsl @('x509', '-in', "$one/inbox/Agent2.crt", '-pubkey', '-noout', '-out', $peerKey)
    $wrapped = "$one/messages/binary/session.key.enc"
    $encrypted = Invoke-OpenSsl @('pkeyutl', '-encrypt', '-inkey', $peerKey, '-pubin',
        '-pkeyopt', 'rsa_padding_mode:pkcs1', '-in', $hexFile, '-out', $wrapped)
    $received = "$two/inbox/session.key.enc"
    Send-LabFile $wrapped "$Exchange/session.key.enc" $received
    $private = "$two/private/agent.key"
    $pass = "$two/private/passphrase.txt"
    $recovered = "$two/private/session.key"
    $decrypted = Invoke-OpenSsl @('pkeyutl', '-decrypt', '-inkey', $private, '-passin', "file:$pass",
        '-pkeyopt', 'rsa_padding_mode:pkcs1', '-in', $received, '-out', $recovered)
    $equal = Test-SameBytes $hexFile $recovered
    $length = (Get-Item -LiteralPath $wrapped).Length
    $observed = "RSA encrypt exit=$($encrypted.Code); decrypt exit=$($decrypted.Code); envelope $length bytes; igualdade: $equal"
    Add-Evidence 'session.txt' "RSAES-PKCS1-v1_5; chave gerada por OpenSSL rand (128 bits, 32 caracteres hex ASCII). $observed"
    Add-Result 'P07' 'Transporte RSA da chave de sessão' 'Envelope de 256 bytes e igualdade exata das chaves' $observed ($equal -and $length -eq 256) 'session.txt'
}

function Send-LabMessage {
    param([string]$Id, [string]$Sender, [string]$Receiver, [string]$Message)
    $from = $Agents[$Sender]
    $to = $Agents[$Receiver]
    $original = "$from/messages/original/$Id.txt"
    $binary = "$from/messages/binary/$Id.enc"
    $base64 = "$from/messages/binary/$Id.b64"
    $inbound = "$to/inbox/$Id.b64"
    $received = "$to/messages/binary/$Id-received.enc"
    $recovered = "$to/messages/recovered/$Id.txt"

    Set-LabText $original $Message
    Invoke-LabAes "$from/private/session.key" $original $binary
    $null = Invoke-OpenSsl @('base64', '-A', '-in', $binary, '-out', $base64)
    Send-LabFile $base64 "$Exchange/$Id.b64" $inbound
    $null = Invoke-OpenSsl @('base64', '-d', '-A', '-in', $inbound, '-out', $received)
    Invoke-LabAes "$to/private/session.key" $received $recovered -Decrypt

    $plainSize = (Get-Item -LiteralPath $original).Length
    $cipherSize = (Get-Item -LiteralPath $binary).Length
    $same = (Test-SameBytes $binary $received) -and (Test-SameBytes $original $recovered)
    $digest = (Get-FileHash -LiteralPath $original -Algorithm SHA256).Hash
    $recoveredDigest = (Get-FileHash -LiteralPath $recovered -Algorithm SHA256).Hash
    $observed = "UTF-8 $plainSize bytes; cifrado $cipherSize bytes; igualdade binária: $same"
    Add-Evidence 'messages.txt' "$Id ${Sender}->${Receiver}: $observed; SHA256 original=$digest; SHA256 recuperado=$recoveredDigest"
    Add-Result $Id "$Sender envia texto UTF-8 a $Receiver" 'Base64 reversível e recuperação byte a byte' $observed $same 'messages.txt'
}

function Invoke-MessageExperiments {
    Initialize-AesBridge
    Send-LabMessage 'A' 'Agent2' 'Agent1' 'Primeira mensagem do laboratório.'
    Send-LabMessage 'B' 'Agent1' 'Agent2' 'Resposta recebida com êxito.'
    Send-LabMessage 'C1' 'Agent2' 'Agent1' 'OK'
    Send-LabMessage 'C2' 'Agent1' 'Agent2' "  Olá, João!`r`nAção, água, avô e coração.`n "
    Send-LabMessage 'C3' 'Agent2' 'Agent1' '0123456789ABCDEF'
    Send-LabMessage 'C4' 'Agent1' 'Agent2' ('Mensagem longa de teste com pontuação. ' * 11)
}
