# Guia de implementação e utilização da V2

`controller.py` e `agent.py` selecionam a versão por CLI. A V2 é usada por omissão e pode ser pedida com `--protocol v2`. Para a V1, usar `--protocol v1` em cada papel. Cada ligação usa exclusivamente o codec da versão escolhida. O TCP, os perfis X.509, a serialização de chaves e as emissões reutilizam os módulos comuns.

- `v2/provisioning.py` guarda autorizações no SQLite administrativo. A chave autorizada é verificada antes da emissão e o comando de configuração recusa uma substituição.
- `v2/protocol.py` define os tipos de frame e a serialização canónica.
- `v2/authentication.py`, `v2/key_schedule.py` e `v2/handshake.py` implementam PSS, OAEP, HKDF, HMAC e a máquina de estados da negociação.
- `v2/session.py` protege os registos GCM por direção e controla os contadores. `v2/messaging.py` implementa o diálogo e o fecho autenticado, incluindo o fecho ao atingir o último contador reservado.

## Primeira execução manual

Executar a partir da raiz do projeto. Usar três terminais PowerShell e a `.venv` preparada. A V2 guarda a identidade no subdiretório `v2/` do caminho indicado por `--store`. Usar a frase-passe própria de cada entidade, introduzida sem eco, nos respetivos comandos.

Em qualquer terminal, preparar a CA e obter as impressões digitais SPKI públicas. A raiz e as chaves são reutilizadas nos reinícios do mesmo armazenamento V2.

```powershell
$lab = 'activity_3_python/runtime/manual-v2'
$python = '.\.venv\Scripts\python.exe'
& $python activity_3_python/src/controller.py init --protocol v2 --store "$lab/Controller"
& $python activity_3_python/src/agent.py provision --protocol v2 --agent-id Agent1 --store "$lab/Agent1"
& $python activity_3_python/src/agent.py provision --protocol v2 --agent-id Agent2 --store "$lab/Agent2"
```

Confirmar a proveniência das impressões digitais públicas `spki_sha256` antes de autorizar. O comando usa a frase-passe do Controller. Verificar igualmente a proveniência da raiz, com a impressão digital X.509 do evento `identity_ready`, antes de a copiar por via local. Uma raiz já instalada só é aceite se for igual.

```powershell
$agent1Fingerprint = Read-Host 'SHA-256 do SPKI verificado de Agent1'
$agent2Fingerprint = Read-Host 'SHA-256 do SPKI verificado de Agent2'
& $python activity_3_python/src/controller.py authorize --protocol v2 --store "$lab/Controller" --agent-id Agent1 --fingerprint $agent1Fingerprint
if ($LASTEXITCODE) { throw 'Agent1 authorization failed' }
& $python activity_3_python/src/controller.py authorize --protocol v2 --store "$lab/Controller" --agent-id Agent2 --fingerprint $agent2Fingerprint
if ($LASTEXITCODE) { throw 'Agent2 authorization failed' }
$root = "$lab/Controller/v2/identity/controller.crt"
foreach ($role in 'Agent1', 'Agent2') {
    $trusted = "$lab/$role/v2/trusted-root.crt"
    if (Test-Path -LiteralPath $trusted) {
        if ((Get-FileHash $trusted).Hash -ne (Get-FileHash $root).Hash) { throw 'Trust anchor differs' }
    } else {
        Copy-Item -LiteralPath $root -Destination $trusted
    }
}
```

**Terminal 1 — Controller**

```powershell
& .\.venv\Scripts\python.exe activity_3_python/src/controller.py serve --protocol v2 --store activity_3_python/runtime/manual-v2/Controller --port 5000
```

**Terminal 3 — Agent2**, após o evento `listening` do Controller.

```powershell
& .\.venv\Scripts\python.exe activity_3_python/src/agent.py listen --protocol v2 --store activity_3_python/runtime/manual-v2/Agent2 --port 5002 --controller-port 5000 --timeout 120
```

**Terminal 2 — Agent1**, após o evento `listening` de Agent2.

```powershell
& .\.venv\Scripts\python.exe activity_3_python/src/agent.py connect --protocol v2 --store activity_3_python/runtime/manual-v2/Agent1 --port 5002 --controller-port 5000 --timeout 120
```

Os processos escutam em loopback. Agent2 envia primeiro após a confirmação. Usar `/quit` no turno de envio para fechar. Os Agents terminam no fim da sessão e o Controller pode ser interrompido com Ctrl+C. Consultar `--help` para endereços, portas e prazos.

## Demonstração automática e testes

```powershell
& .\activity_3_python\scripts\run_demo.ps1 -Protocol v2
& .\activity_3_python\scripts\run_tests.ps1 -Suite v1
& .\activity_3_python\scripts\run_tests.ps1 -Suite v2
& .\activity_3_python\scripts\run_tests.ps1 -Suite all
```

A demonstração provisiona uma CA e dois SPKI novos por uma API local, copia apenas a raiz para os Agents e executa os três processos TCP. As frases-passe aleatórias chegam por pipes anónimos. Os testes e as demonstrações usam portas dinâmicas. O material privado, SQLite e logs brutos ficam em `runtime/`. Os relatórios sanitizados ficam em `evidence/v2/`. Consultar os [resultados](validation_results.md).
