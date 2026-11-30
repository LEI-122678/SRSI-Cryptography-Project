function New-EncryptedKey {
    param([string]$Key, [string]$PasswordFile)
    $null = Invoke-OpenSsl @('rand', '-hex', '-out', $PasswordFile, '32')
    $null = Invoke-OpenSsl @('genpkey', '-algorithm', 'RSA', '-pkeyopt', 'rsa_keygen_bits:2048',
        '-aes-256-cbc', '-pass', "file:$PasswordFile", '-out', $Key)
}

function Get-PublicKeyFromCertificate {
    param([string]$Certificate)
    (Invoke-OpenSsl @('x509', '-in', $Certificate, '-noout', '-pubkey')).Text.Trim()
}

function Get-PrivateKeyPublicPart {
    param([string]$Key, [string]$PasswordFile)
    (Invoke-OpenSsl @('pkey', '-in', $Key, '-passin', "file:$PasswordFile", '-pubout')).Text.Trim()
}

function Confirm-CertificateProfile {
    param([string]$Certificate, [string]$Subject, [int]$Days, [switch]$IsCA)
    $info = (Invoke-OpenSsl @('x509', '-in', $Certificate, '-noout', '-nameopt', 'RFC2253',
        '-subject', '-issuer', '-serial', '-dates', '-dateopt', 'iso_8601', '-sha256', '-fingerprint',
        '-ext', 'basicConstraints,keyUsage,subjectKeyIdentifier,authorityKeyIdentifier')).Text
    $description = (Invoke-OpenSsl @('x509', '-in', $Certificate, '-noout', '-text')).Text
    $from = [regex]::Match($info, '(?m)^notBefore=(.+)$').Groups[1].Value.Trim()
    $until = [regex]::Match($info, '(?m)^notAfter=(.+)$').Groups[1].Value.Trim()
    $culture = [Globalization.CultureInfo]::InvariantCulture
    $lifetime = ([DateTimeOffset]::Parse($until, $culture) - [DateTimeOffset]::Parse($from, $culture)).TotalDays
    $constraints = if ($IsCA) { 'CA:TRUE,\s*pathlen:0' } else { 'CA:FALSE' }
    $usage = if ($IsCA) { 'Certificate Sign, CRL Sign' } else { 'Digital Signature, Key Encipherment' }
    Add-Evidence 'certificates.txt' "[$Subject] RSA 2048 / SHA-256 esperado; validade observada: $lifetime dias"
    Add-Evidence 'certificates.txt' $info
    $info -match "(?m)^subject=CN=$Subject\s*$" -and $info -match '(?m)^issuer=CN=Controller\s*$' -and
        $info -match "Basic Constraints: critical\s+$constraints" -and $info -match "Key Usage: critical\s+$usage" -and
        $info -match 'Subject Key Identifier' -and $info -match 'Authority Key Identifier' -and
        $description -match 'Public-Key:\s*\(2048 bit\)' -and $description -match 'Signature Algorithm: sha256WithRSAEncryption' -and
        $lifetime -eq $Days
}

function Initialize-Controller {
    New-Item -ItemType Directory -Path "$Controller/private", "$Controller/certs", "$Controller/newcerts",
        "$Controller/crl", "$Controller/inbox", $Exchange | Out-Null
    Set-LabText "$Controller/index.txt" ''
    Set-LabText "$Controller/serial" "01`n"
    $key = "$Controller/private/controller.key"
    $passwordFile = "$Controller/private/passphrase.txt"
    $root = "$Controller/certs/controller.crt"
    New-EncryptedKey $key $passwordFile
    $unlocked = Invoke-OpenSsl @('pkey', '-in', $key, '-passin', "file:$passwordFile", '-check', '-noout')
    $envelope = (Invoke-OpenSsl @('asn1parse', '-in', $key)).Text
    $header = [IO.File]::ReadLines((Get-LabPath $key)) | Select-Object -First 1
    $protected = $header -ceq '-----BEGIN ENCRYPTED PRIVATE KEY-----' -and
        $envelope -match 'PBES2' -and $envelope -match 'PBKDF2' -and $envelope -match 'aes-256-cbc'
    $kdfIterations = [regex]::Match($envelope, 'INTEGER\s+:(\w+)').Groups[1].Value
    $prf = [regex]::Match($envelope, 'hmacWithSHA\d+').Value
    if ($protected -and $kdfIterations -and $prf) {
        Add-Evidence 'certificates.txt' ("PKCS#8 do Controller: PBES2, PBKDF2/{0}, {1} iterações, AES-256-CBC." -f
            $prf, [Convert]::ToInt32($kdfIterations, 16))
    }
    $observed = "PEM cifrado e PBES2/PBKDF2/AES-256-CBC: $protected; pkey -check exit=$($unlocked.Code)"
    Add-Result 'P01' 'Chave privada do Controller protegida' 'PKCS#8 cifrado e desbloqueio aceite' $observed ($protected -and $unlocked.Code -eq 0) 'certificates.txt; commands.txt'
    $null = Invoke-OpenSsl @('req', '-config', 'openssl.cnf', '-new', '-x509', '-key', $key, '-passin', "file:$passwordFile",
        '-subj', '/CN=Controller', '-set_serial', '0x1000', '-days', '1825', '-sha256', '-extensions', 'controller_ca_extensions', '-out', $root)
    $checked = Invoke-OpenSsl (Get-RootVerifyArguments $root $root -SelfSigned)
    Add-Evidence 'pki_checks.txt' "Raiz: exit=$($checked.Code); $($checked.Text)"
    $profile = Confirm-CertificateProfile $root 'Controller' 1825 -IsCA
    $matchesKey = (Get-PublicKeyFromCertificate $root) -ceq (Get-PrivateKeyPublicPart $key $passwordFile)
    $observed = "verify -check_ss_sig exit=$($checked.Code); perfil e validade: $profile; correspondência: $matchesKey"
    Add-Result 'P02' 'Raiz autoassinada e correspondente à chave' 'Assinatura válida, perfil CA e mesma chave pública' $observed ($profile -and $matchesKey) 'pki_checks.txt; certificates.txt'
}

function Register-Agents {
    $publicKeys = @{}
    $serials = @{}
    $root = "$Controller/certs/controller.crt"
    $caPassword = "$Controller/private/passphrase.txt"
    foreach ($name in 'Agent1', 'Agent2') {
        $dir = $Agents[$name]
        New-Item -ItemType Directory -Path "$dir/private", "$dir/certs", "$dir/inbox", "$dir/messages/original",
            "$dir/messages/recovered", "$dir/messages/binary" | Out-Null
        $key = "$dir/private/agent.key"
        $passwordFile = "$dir/private/passphrase.txt"
        $csr = "$dir/$name.csr"
        $received = "$Controller/inbox/$name.csr"
        $issued = "$Controller/certs/$name.crt"
        $certificate = "$dir/certs/$name.crt"
        New-EncryptedKey $key $passwordFile
        $null = Invoke-OpenSsl @('req', '-config', 'openssl.cnf', '-new', '-key', $key, '-passin', "file:$passwordFile",
            '-subj', "/CN=$name", '-sha256', '-out', $csr)
        Send-LabFile $csr "$Exchange/$name.csr" $received
        $verified = Invoke-OpenSsl @('req', '-in', $received, '-verify', '-noout')
        $subject = (Invoke-OpenSsl @('req', '-in', $received, '-noout', '-subject', '-nameopt', 'RFC2253')).Text.Trim()
        $accepted = $subject -cmatch '^subject=CN=Agent[12]$' -and $subject -ceq "subject=CN=$name"
        $index = $name.Substring(5)
        Add-Evidence 'pki_checks.txt' "$name CSR: exit=$($verified.Code); $($verified.Text); $subject"
        $observed = "req -verify exit=$($verified.Code); $subject; autorizado: $accepted"
        Add-Result "P03-$index" "Assinatura e registo do CSR de $name" 'Assinatura válida e CN autorizado' $observed ($accepted -and $verified.Text -match 'verify OK') 'pki_checks.txt'
        $emit = Invoke-OpenSsl @('ca', '-config', 'openssl.cnf', '-batch', '-notext', '-extensions', 'agent_cert',
            '-passin', "file:$caPassword", '-in', $received, '-out', $issued)
        Send-LabFile $issued "$Exchange/issued-$name.crt" $certificate
        Send-LabFile $root "$Exchange/root-for-$name.crt" "$dir/certs/controller.crt"
        $profile = Confirm-CertificateProfile $certificate $name 365
        $publicKeys[$name] = Get-PublicKeyFromCertificate $certificate
        $matchesKey = $publicKeys[$name] -ceq (Get-PrivateKeyPublicPart $key $passwordFile)
        $agentEncrypted = ([IO.File]::ReadLines((Get-LabPath $key)) | Select-Object -First 1) -ceq '-----BEGIN ENCRYPTED PRIVATE KEY-----'
        $rootCopy = Test-SameBytes $root "$dir/certs/controller.crt"
        $serials[$name] = (Invoke-OpenSsl @('x509', '-in', $certificate, '-noout', '-serial')).Text.Trim()
        $observed = "ca exit=$($emit.Code); perfil: $profile; chave cifrada: $agentEncrypted; correspondência: $matchesKey; raiz idêntica: $rootCopy"
        Add-Result "P04-$index" "Emissão do certificado de $name" 'Perfil de Agent, chave local cifrada e cópia da raiz' $observed ($profile -and $agentEncrypted -and $matchesKey -and $rootCopy) 'certificates.txt; commands.txt'
    }
    $distinct = $publicKeys.Agent1 -cne $publicKeys.Agent2 -and $serials.Agent1 -cne $serials.Agent2
    $observed = "Agent1 $($serials.Agent1); Agent2 $($serials.Agent2); chaves e séries distintas: $distinct"
    Add-Result 'P05' 'Separação de identidades e chaves' 'Chaves públicas e números de série distintos' $observed $distinct 'certificates.txt'
}

function Confirm-PeerCertificates {
    foreach ($name in 'Agent1', 'Agent2') {
        $peer = if ($name -eq 'Agent1') { 'Agent2' } else { 'Agent1' }
        $dir = $Agents[$name]
        $peerDir = $Agents[$peer]
        $received = "$dir/inbox/$peer.crt"
        Send-LabFile "$peerDir/certs/$peer.crt" "$Exchange/peer-$peer.crt" $received
        $verify = Invoke-OpenSsl (Get-RootVerifyArguments "$dir/certs/controller.crt" $received)
        $subject = (Invoke-OpenSsl @('x509', '-in', $received, '-noout', '-subject', '-nameopt', 'RFC2253')).Text.Trim()
        Add-Evidence 'pki_checks.txt' "$name valida ${peer}: exit=$($verify.Code); $($verify.Text); $subject"
        $observed = "verify exit=$($verify.Code); $subject"
        Add-Result "P06-$($name.Substring(5))" "$name valida o certificado recebido de $peer" 'Cadeia, validade temporal e CN esperado' $observed ($subject -ceq "subject=CN=$peer") 'pki_checks.txt'
    }
}
