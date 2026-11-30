# Validação da V2

As verificações locais usaram Python 3.14.3, `cryptography` 50.0.2 e pytest 9.2.0. A validação da V1 em Linux foi comunicada pelo utilizador. As tabelas abaixo referem-se às execuções locais.

## Demonstrações finais

| Execução | Ambiente | Resultado | Duração | Evidências |
| --- | --- | --- | --- | --- |
| `run-20261130T150120Z-c5ce065b` | Windows PowerShell 5.1 | 13 PASS, 0 FAIL | 1,536 s | [Markdown](../../evidence/v2/run-20261130T150120Z-c5ce065b/validation_results.md) · [CSV](../../evidence/v2/run-20261130T150120Z-c5ce065b/validation_results.csv) · [Comandos](../../evidence/v2/run-20261130T150120Z-c5ce065b/commands.txt) |
| `run-20261130T150122Z-2d194f6c` | PowerShell 7 | 13 PASS, 0 FAIL | 1,188 s | [Markdown](../../evidence/v2/run-20261130T150122Z-2d194f6c/validation_results.md) · [CSV](../../evidence/v2/run-20261130T150122Z-2d194f6c/validation_results.csv) · [Comandos](../../evidence/v2/run-20261130T150122Z-2d194f6c/commands.txt) |

Em cada execução, três PID distintos usaram TCP loopback. O Controller verificou dois SPKI autorizados e emitiu dois certificados. Os Agents validaram os certificados e as assinaturas dos pares, confirmaram a chave antes da aplicação, recuperaram seis mensagens e fecharam com `CLOSE/CLOSE_ACK`. As mensagens incluíram zero bytes, caracteres portugueses e um texto de 1008 bytes. Os listeners puderam ser reabertos após a saída dos processos. A [auditoria](../../evidence/v2/audit.txt) confirmou seis chaves RSA novas face a 21 chaves públicas locais anteriores e duas sessões independentes.

## Pytest

| Suite | Casos | Unitários | Integração | Negativos, sobrepostos às categorias | PASS | FAIL | Evidências |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Regressão V1 | 57 | 52 | 5 | 40 | 57 | 0 | [Markdown](../../evidence/v2/test-v1-20261130T150120Z-8df03b06/validation_results.md) · [CSV](../../evidence/v2/test-v1-20261130T150120Z-8df03b06/validation_results.csv) |
| V2 | 47 | 40 | 7 | 29 | 47 | 0 | [Markdown](../../evidence/v2/test-v2-20261130T150120Z-e9a60006/validation_results.md) · [CSV](../../evidence/v2/test-v2-20261130T150120Z-e9a60006/validation_results.csv) |
| Completa | 104 | 92 | 12 | 69 | 104 | 0 | [Markdown](../../evidence/v2/test-all-20261130T150120Z-ff4528f6/validation_results.md) · [CSV](../../evidence/v2/test-all-20261130T150120Z-ff4528f6/validation_results.csv) · [Resumo pytest](../../evidence/v2/test-all-20261130T150120Z-ff4528f6/pytest.txt) |

Os testes V2 incluem os vetores de HKDF-SHA256 do RFC 5869 e de AES-128-GCM para texto vazio. Verificaram autorização inicial, tentativa de substituição de SPKI, PSS, OAEP, separação de chaves, HMAC, AAD, tags, nonces, contadores, limites e encerramento autenticado. Nos ensaios de alteração, replay, sessão, direção e sequência incorretas, a receção não avançou o contador. Em TCP real, certificado inválido, confirmação errada, aplicação prematura ou versão V1 levaram o processo V2 a fechar a ligação sem fornecer dados de aplicação. Um recetor V1 também rejeitou um frame V2.

As primeiras execuções V2 e as matrizes preliminares continuam em `evidence/v2/`. Todas as demonstrações da V2 e as suites pytest registadas nesta fase passaram. Os relatórios históricos da V1, incluindo tentativas iniciais falhadas dessa fase, foram preservados.
