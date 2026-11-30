# Atividade 3 — Protocolos V1 e V2 em Python

Laboratório local de SRSI. O Controller emite certificados X.509 e os Agents comunicam diretamente por TCP. A V1 reproduz o exemplo académico com RSA PKCS#1 v1.5 e AES-128-ECB. A [V2](docs/v2/README.md) acrescenta registo por SPKI autorizado, autenticação mútua, RSA-OAEP, confirmação HMAC e AES-GCM com contadores autenticados.

## Executar

A partir da raiz do projeto, com a `.venv` existente e as dependências de [requirements.txt](../requirements.txt):

```powershell
& .\activity_3_python\scripts\run_demo.ps1 -Protocol v1
& .\activity_3_python\scripts\run_demo.ps1 -Protocol v2
& .\activity_3_python\scripts\run_tests.ps1 -Suite all
```

Os scripts usam a `.venv` e criam diretórios distintos por execução. Se a política local impedir os scripts, chamar `src/demo.py --protocol v1`, `src/demo.py --protocol v2` ou `src/run_tests.py --suite all` com o mesmo interpretador, usando o caminho a partir da raiz. A V2 é a versão por omissão. A reprodução da V1 exige `--protocol v1` nos três papéis. A versão de uma ligação permanece fixa.

- [V1 — Guia](implementation_guide.md) · [Formato](protocol_format.md) · [Resultados](validation_results.md) · [Observações de segurança](security_observations.md)
- [V2 — Especificação, diagramas, guia e resultados](docs/v2/README.md)

## Exportar para revisão

Executar a partir da raiz do repositório. A lista de inclusão abrange código, testes, dependências, documentação e evidências públicas. As referências a outras atividades destinam-se ao repositório completo.

```powershell
& .\.venv\Scripts\python.exe scripts/export_python_review.py outputs/activity_3_python_review.zip --verify
& .\.venv\Scripts\python.exe scripts/export_python_review.py outputs/activity_3_python_review_next.zip
```
