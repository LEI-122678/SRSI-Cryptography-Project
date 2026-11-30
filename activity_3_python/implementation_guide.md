# Guia de implementação

O documento de apoio, p. 7, pede uma implementação do Controller e dos Agents. A V1 segue as [três sequências da Atividade 1](../activity_1_design/protocol_specification.md) e conserva a representação hexadecimal dentro do envelope RSA, o padding e o AES da [demonstração OpenSSL](../activity_2_openssl/implementation_guide.md).

## Arquitetura e módulos

- `controller.py` gere a identidade da CA, escuta pedidos de registo TCP e emite ou recupera um certificado da base local SQLite.
- `agent.py` gere o próprio PEM cifrado, a raiz provisionada, o certificado local e a ligação direta. Agent1 inicia a sessão. Agent2 escuta uma ligação por invocação.
- `common/` contém as funções de chaves e X.509, armazenamento, mensagens, delimitação e TCP, CLI e escrita de evidências. A cifragem e as validações recorrem diretamente a `cryptography`.
- `v1/session.py` contém a troca de certificados e o transporte RSA. `v1/messaging.py` contém a cifragem de aplicação, o diálogo e o encerramento. Estes módulos concentram as escolhas de sessão e de cifragem da V1. Uma futura V2 pode reutilizar transporte, armazenamento e partes do registo, com um formato e estados explícitos para essa versão.
- `demo.py` inicia três processos reais, guarda logs sanitizados e verifica os resultados. `run_tests.py` corre pytest e gera os resultados públicos a partir do JUnit local.

## Correspondência com a especificação

1. **Controller, operações 1–5.** Gera RSA 2048 com expoente 65537. Serializa a chave em PKCS#8 PEM cifrado, cria a raiz autossinada com SHA-256 e publica os dois ficheiros de identidade em conjunto no diretório `identity/`. A raiz tem 1825 dias, `CA:TRUE`, `pathLen=0`, usos críticos de assinatura de certificados e CRL, SKI e AKI. Um arranque normal exige a identidade existente e a frase-passe correta. `--initialize` permite criar uma identidade num diretório novo e preserva uma identidade existente.
2. **Agent, operações 1–9.** Carrega a raiz previamente provisionada, gera ou abre a sua chave própria e assina o CSR. O Controller exige um CN exato da lista local, prova de posse no CSR, RSA 2048 e assinatura RSA/SHA-256. Emite um certificado de 365 dias com `CA:FALSE`, usos críticos de assinatura e cifragem de chave, SKI e AKI. SQLite guarda séries aleatórias únicas por CA e mantém o vínculo entre o CN e a chave inicialmente registada. Se o mesmo pedido for repetido, devolve o certificado ainda válido. Para uma renovação com a mesma chave, conserva o histórico. O Agent confere o CN, a cadeia de um emissor, a validade, o perfil, a correspondência com a própria chave e a identidade byte a byte da raiz recebida em DER.
3. **Comunicação, operações 1–8.** Os Agents trocam certificados diretamente e validam o do par com a sua raiz. Agent1 gera 16 bytes aleatórios, converte-os para 32 caracteres hexadecimais ASCII e cifra-os com RSAES-PKCS1-v1_5 para Agent2. Agent2 verifica o comprimento e formato depois de recuperar o conteúdo com a sua chave privada.
4. **Comunicação, operações 9–14.** Agent2 envia primeiro. Os Agents alternam mensagens UTF-8 cifradas com AES-128-ECB e PKCS#7. O texto cifrado segue em Base64. O recetor valida o formato e apresenta o texto recuperado. Os detalhes de fio estão no [formato TCP](protocol_format.md).

## Execução manual em três terminais

Usar PowerShell na raiz do projeto em cada terminal. A primeira execução usa `activity_3_python/runtime/manual`. Cada processo pede a sua frase-passe através de `getpass`. Usar uma frase-passe diferente por entidade e a mesma frase-passe dessa entidade ao reiniciar.

**Terminal 1, Controller**

```powershell
$lab = 'activity_3_python/runtime/manual'
& .\.venv\Scripts\python.exe activity_3_python/src/controller.py serve --protocol v1 --initialize --store "$lab/Controller" --bind 127.0.0.1 --port 5000
```

Aguardar o evento `listening`. O comando `init` permite gerar a raiz sem abrir um listener. Para reiniciar o Controller no mesmo diretório, executar `serve` com as mesmas opções e dispensar `--initialize`. O certificado raiz persiste e a base local conserva as emissões.

**Configuração local de confiança, uma vez antes de arrancar os Agents**

Obter `controller.crt` diretamente do armazenamento do Controller controlado pelo operador. Conferir a impressão digital SHA-256 do evento `identity_ready` com a referência indicada no canal local de confiança. Para a raiz PEM, é possível obter a impressão digital X.509 com `openssl x509 -in <controller.crt> -noout -sha256 -fingerprint` como verificação externa facultativa. O comando lê apenas o certificado público e não é usado pela aplicação.

```powershell
$lab = 'activity_3_python/runtime/manual'
$root = "$lab/Controller/identity/controller.crt"
foreach ($role in 'Agent1', 'Agent2') {
    New-Item -ItemType Directory -Path "$lab/$role" -Force | Out-Null
    $pin = "$lab/$role/trusted-root.crt"
    if (Test-Path -LiteralPath $pin) {
        if ((Get-FileHash -LiteralPath $pin).Hash -ne (Get-FileHash -LiteralPath $root).Hash) {
            throw "Trusted root differs for $role"
        }
    } else {
        Copy-Item -LiteralPath $root -Destination $pin
    }
}
```

**Terminal 3, Agent2**

```powershell
$lab = 'activity_3_python/runtime/manual'
& .\.venv\Scripts\python.exe activity_3_python/src/agent.py listen --protocol v1 --store "$lab/Agent2" --host 127.0.0.1 --port 5002 --controller-port 5000 --timeout 120
```

**Terminal 2, Agent1**

Aguardar o evento `listening` do Agent2 e iniciar a ligação.

```powershell
$lab = 'activity_3_python/runtime/manual'
& .\.venv\Scripts\python.exe activity_3_python/src/agent.py connect --protocol v1 --store "$lab/Agent1" --host 127.0.0.1 --port 5002 --controller-port 5000 --timeout 120
```

Agent2 introduz a primeira mensagem. Alternar entre os terminais dentro do prazo escolhido para a ligação. No turno de envio, usar `/quit` para encerrar a sessão. O Controller permanece disponível para novos registos até ser interrompido com Ctrl+C. O IP de registo do Agent é configurável com `--controller-host`. Agent1 usa uma porta local dinâmica por omissão. A opção `--source-port 5001` fixa a porta se estiver disponível. Os endereços configuráveis pertencem ao intervalo IPv4 de loopback. As portas `0` são usadas para listeners dinâmicos da demonstração e dos testes.

## Demonstração e testes

```powershell
& .\activity_3_python\scripts\run_demo.ps1 -Protocol v1
& .\activity_3_python\scripts\run_tests.ps1 -Suite v1
```

Cada demonstração começa com um novo Controller, prepara as cópias da raiz a partir desse diretório local e lança os dois Agents. A orquestração entrega frases-passe aleatórias uma vez por pipe anónimo de stdin. Cada processo usa a própria chave e as chaves de sessão ficam em memória. A demonstração verifica seis mensagens, incluindo uma vazia e outra longa, termina os processos e verifica se as portas podem voltar a ser abertas. Os testes usam portas dinâmicas e diretórios próprios. Logs brutos e relatórios JUnit ficam em `runtime/`. Os resultados partilháveis ficam em [`evidence/`](validation_results.md).
