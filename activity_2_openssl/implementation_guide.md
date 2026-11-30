# Guia de implementação em OpenSSL

Referências de percurso. Inicialização do Controller, figura 2 e p. 4. Registo dos Agents, figura 3 e p. 5. Troca de certificados e transporte da chave, figura 4, passos 1–8 e p. 6. Mensagens, figura 4, passos 9–14 e pp. 6–7. A numeração dos passos é a da [Atividade 1](../activity_1_design/protocol_specification.md).

## Parâmetros e configuração

- **Documento de apoio.** CA X.509 autossinada, CSR assinado, verificação por referência à raiz, RSA para transportar uma chave aleatória de 128 bits representada em hexadecimal e AES-128-ECB com Base64. O exemplo indica 1825 dias para a raiz e apresenta 365 dias na geração do pedido do Agent.
- **Parâmetros desta fase.** RSA de 2048 bits e SHA-256 para certificados e CSR. A raiz tem 1825 dias e os certificados de Agent têm 365 dias a partir da emissão. A opção `-days` tem efeito na emissão de certificados, incluindo o `req -x509` da raiz. O pedido PKCS#10 tem sujeito, chave pública e assinatura, com a validade definida na emissão. [OpenSSL `req`](https://docs.openssl.org/4.0/man1/openssl-req/)
- **Política local.** A CA exige `commonName` e guarda o índice, a série e cópias dos certificados emitidos. Antes de emitir, o procedimento compara o sujeito RFC 2253 com o CN esperado, `Agent1` ou `Agent2`. Um CSR com outra identidade ou com assinatura inválida impede a emissão. A lista de identificadores é aplicada pelo procedimento de registo, pois a configuração `commonName = supplied` exige apenas a presença do atributo. As extensões do CSR não são copiadas.
- **Perfis X.509.** A raiz tem `CA:TRUE, pathlen:0` e `keyCertSign,cRLSign` críticos. Os Agents têm `CA:FALSE` e `digitalSignature,keyEncipherment` críticos. Todos incluem SKI e AKI. O diretório `crl/` replica a preparação da p. 4. O fluxo académico demonstra validação na data atual e utiliza a raiz explícita de cada Agent.
- **Proteção local.** O PDF descreve um segredo simétrico para proteger a chave privada. Nesta execução, `rand -hex ... 32` cria uma frase-passe aleatória para cada entidade com 256 bits de entropia de entrada. `genpkey` guarda diretamente um PEM PKCS#8 cifrado. O envelope observado usa PBES2, PBKDF2 com HMAC-SHA256 (2048 iterações na configuração implícita observada) e AES-256-CBC. O OpenSSL deriva a chave de proteção a partir da frase-passe. Os processos recebem referências `file:...` e leem os ficheiros locais.

## Reprodução manual em PowerShell

Executar os blocos a partir da raiz do projeto e na mesma sessão. Verificar `$LASTEXITCODE` depois de cada invocação nativa. Se um comando positivo falhar ou uma verificação produzir um resultado inesperado, interromper. O script principal aplica essas verificações e preserva os resultados de outras execuções.

### Controller, operações 1–5

```powershell
Set-Location .\activity_2_openssl
$script:ActivityRoot = (Get-Location).Path
$script:OpenSsl = (Get-Command openssl -CommandType Application | Select-Object -First 1).Source
. ./scripts/Common.ps1
. ./scripts/Session.ps1
$id = 'manual-' + [Guid]::NewGuid().ToString('N')
$Run = "runtime/$id"
$Evidence = "evidence/$id"
$Controller = "$Run/Controller"
$Exchange = "$Run/exchange"
$Agents = @{ Agent1 = "$Run/Agent1"; Agent2 = "$Run/Agent2" }
$Results = [Collections.Generic.List[object]]::new()
$previousCaDir = $env:SRSI_CA_DIR
$env:SRSI_CA_DIR = $Controller
New-Item -ItemType Directory $Evidence,$Exchange,"$Controller/private","$Controller/certs",
    "$Controller/newcerts","$Controller/crl","$Controller/inbox" | Out-Null
Set-LabText "$Controller/index.txt" ''
Set-LabText "$Controller/serial" "01`n"
$caKey = "$Controller/private/controller.key"
$caPass = "$Controller/private/passphrase.txt"
$root = "$Controller/certs/controller.crt"
openssl rand -hex -out $caPass 32
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -aes-256-cbc -pass "file:$caPass" -out $caKey
openssl req -config openssl.cnf -new -x509 -key $caKey -passin "file:$caPass" -subj /CN=Controller -set_serial 0x1000 -days 1825 -sha256 -extensions controller_ca_extensions -out $root
openssl pkey -in $caKey -passin "file:$caPass" -check -noout
openssl verify -x509_strict -no-CApath -no-CAstore -CAfile $root -check_ss_sig $root
openssl x509 -in $root -noout -subject -issuer -dates -sha256 -fingerprint -text
```

`Set-LabText` usa UTF-8 sem BOM e substitui os exemplos com `touch` e redirecionamento. `genpkey` executa a criação, proteção e escrita da chave. `req -x509` usa essa chave para assinar a raiz. `pkey -check` testa o desbloqueio e `verify -check_ss_sig` verifica também a assinatura da âncora. Para validar o emparelhamento, comparar na memória a saída pública de `pkey -pubout` com a de `x509 -pubkey -noout`. O módulo `Pki.ps1` também identifica a proteção do PEM através de `asn1parse` e só regista os parâmetros públicos do envelope.

### Agents, operações 1–9 e troca de certificados

Repetir o bloco para cada identificador indicado na primeira linha. `Send-LabFile` copia um artefacto do emissor para `exchange/` e depois para o destino local.

```powershell
$name = 'Agent1'                 # Repetir com Agent2
$agent = $Agents[$name]
New-Item -ItemType Directory "$agent/private","$agent/certs","$agent/inbox",
    "$agent/messages/original","$agent/messages/binary","$agent/messages/recovered" | Out-Null
$key = "$agent/private/agent.key"
$pass = "$agent/private/passphrase.txt"
$csr = "$agent/$name.csr"
$received = "$Controller/inbox/$name.csr"
$issued = "$Controller/certs/$name.crt"
openssl rand -hex -out $pass 32
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -aes-256-cbc -pass "file:$pass" -out $key
openssl req -config openssl.cnf -new -key $key -passin "file:$pass" -subj "/CN=$name" -sha256 -out $csr
Send-LabFile $csr "$Exchange/$name.csr" $received
openssl req -in $received -noout -verify
if ($LASTEXITCODE -ne 0) { throw 'Invalid CSR signature.' }
$subject = openssl req -in $received -noout -subject -nameopt RFC2253
if ($LASTEXITCODE -ne 0 -or $name -cnotmatch '^Agent[12]$' -or $subject -cne "subject=CN=$name") { throw 'Unauthorized subject.' }
openssl ca -config openssl.cnf -batch -notext -extensions agent_cert -passin "file:$caPass" -in $received -out $issued
Send-LabFile $issued "$Exchange/issued-$name.crt" "$agent/certs/$name.crt"
Send-LabFile $root "$Exchange/root-for-$name.crt" "$agent/certs/controller.crt"
openssl x509 -in "$agent/certs/$name.crt" -noout -subject -issuer -serial -dates -sha256 -fingerprint -text
```

`req -verify` verifica a assinatura do CSR. `req -text` destina-se a inspeção. `ca` lê o CSR verificado, assina o certificado e atualiza o índice e o serial. O nome do ficheiro de chave é sempre `agent.key` dentro do domínio local de cada Agent.

```powershell
$one = $Agents.Agent1
$two = $Agents.Agent2
Send-LabFile "$one/certs/Agent1.crt" "$Exchange/peer-Agent1.crt" "$two/inbox/Agent1.crt"
Send-LabFile "$two/certs/Agent2.crt" "$Exchange/peer-Agent2.crt" "$one/inbox/Agent2.crt"
openssl verify -x509_strict -no-CApath -no-CAstore -CAfile "$one/certs/controller.crt" "$one/inbox/Agent2.crt"
openssl verify -x509_strict -no-CApath -no-CAstore -CAfile "$two/certs/controller.crt" "$two/inbox/Agent1.crt"
openssl x509 -noout -subject -nameopt RFC2253 -in "$one/inbox/Agent2.crt"
openssl x509 -noout -subject -nameopt RFC2253 -in "$two/inbox/Agent1.crt"
```

Confirmar `CN=Agent2` e `CN=Agent1` na ordem acima. `verify` verifica a cadeia e a validade à hora atual. O CN é um identificador da aplicação fictícia. A comparação do identificador esperado é uma verificação local adicional.

### Transporte RSA, operações 5–8

```powershell
$session1 = "$one/private/session.key"
$session2 = "$two/private/session.key"
$publicKey = "$one/inbox/Agent2.pub"
$wrapped = "$one/messages/binary/session.key.enc"
$receivedWrapped = "$two/inbox/session.key.enc"
$agent2Pass = "$two/private/passphrase.txt"
openssl rand -hex -out $session1 16
$hex = [IO.File]::ReadAllText((Get-LabPath $session1), [Text.Encoding]::ASCII).Trim()
if ($hex -cnotmatch '^[0-9a-f]{32}$') { throw 'Invalid hexadecimal format.' }
Set-LabText $session1 $hex
openssl x509 -in "$one/inbox/Agent2.crt" -pubkey -noout -out $publicKey
openssl pkeyutl -encrypt -inkey $publicKey -pubin -pkeyopt rsa_padding_mode:pkcs1 -in $session1 -out $wrapped
Send-LabFile $wrapped "$Exchange/session.key.enc" $receivedWrapped
openssl pkeyutl -decrypt -inkey "$two/private/agent.key" -passin "file:$agent2Pass" -pkeyopt rsa_padding_mode:pkcs1 -in $receivedWrapped -out $session2
if (-not (Test-SameBytes $session1 $session2)) { throw 'Session keys differ.' }
```

Usa-se `-out` para evitar a codificação dependente da versão do PowerShell no redirecionamento de ficheiros. O ficheiro transportado tem 32 caracteres ASCII sem BOM, espaços ou quebras de linha. `x509 -pubkey` extrai a chave pública para um nome coerente, `Agent2.pub`. `pkeyutl -pkeyopt rsa_padding_mode:pkcs1` torna explícito o RSAES-PKCS1-v1_5 do exemplo. A verificação da chave RSA incorreta considera a possibilidade de rejeição implícita e usa também a comparação de bytes. [OpenSSL RSA](https://docs.openssl.org/4.0/man7/EVP_ASYM_CIPHER-RSA/)

### Mensagens, operações 9–14

A opção `enc -K` do PDF exige o valor hexadecimal como argumento. Nesta atividade, `Invoke-LabAes` carrega a API `EVP_aes_128_ecb` da `libcrypto` distribuída com a CLI, descodifica o hexadecimal dentro do processo e usa o padding padrão de bloco (PKCS#7). Base64 é feito pela CLI, com `-A` para obter uma linha.

```powershell
$version = Invoke-OpenSsl @('version')
Initialize-AesBridge
$from = $two
$to = $one
$name = 'manual-a'
$original = "$from/messages/original/$name.txt"
$binary = "$from/messages/binary/$name.enc"
$transport = "$from/messages/binary/$name.b64"
$decoded = "$to/messages/binary/$name-received.enc"
$recovered = "$to/messages/recovered/$name.txt"
Set-LabText $original 'Olá, comunicação de teste.'
Invoke-LabAes "$from/private/session.key" $original $binary
openssl base64 -A -in $binary -out $transport
Send-LabFile $transport "$Exchange/$name.b64" "$to/inbox/$name.b64"
openssl base64 -d -A -in "$to/inbox/$name.b64" -out $decoded
Invoke-LabAes "$to/private/session.key" $decoded $recovered -Decrypt
if (-not (Test-SameBytes $original $recovered)) { throw 'Message mismatch.' }
```

Para a experiência B, trocar `$from` e `$to`, escolher outro `$name` e escrever a resposta. Para C, repetir nos dois sentidos com tamanhos distintos, acentos e quebras de linha. Para executar os ensaios negativos e a medição ECB na execução manual, carregar também `Pki.ps1` e `Validation.ps1` e chamar `Invoke-NegativeTests` e `Invoke-EcbPatternTest`. O módulo usa `pkey -check` com uma frase-passe incorreta, `x509 -req` para o certificado de controlo da outra CA, `x509/req -outform DER` para gerar cópias adulteradas, `verify` e `req -verify` para verificar a rejeição, e `pkeyutl -decrypt` com uma chave privada alternativa. Terminar a sessão ou restaurar `$env:SRSI_CA_DIR = $previousCaDir`. [OpenSSL enc](https://docs.openssl.org/4.0/man1/openssl-enc/) · [OpenSSL EVP](https://docs.openssl.org/4.0/man3/EVP_EncryptInit/)
