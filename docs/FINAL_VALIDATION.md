# Validação final

Em 30 de novembro de 2026, a instalação limpa em Windows utilizou uma cópia local do inventário do projeto, com a sua própria `.venv`. Python 3.14.3, `cryptography` 50.0.2, pytest 9.2.0 e Matplotlib 3.10.8. OpenSSL CLI 4.0.3, Windows PowerShell 5.1 e Git 2.45.1.windows.1. A instalação dos dois ficheiros de dependências e `pip check` terminaram com sucesso.

| Verificação | Resultado | Evidência |
| --- | --- | --- |
| Atividade 2, OpenSSL | 22/22 | [CSV](evidence/phase7/openssl.csv) |
| Demonstração Python V1 explícita | 10/10 | [CSV](evidence/phase7/demo-v1.csv) |
| Demonstração Python V2 por omissão | 13/13 | [CSV](evidence/phase7/demo-v2.csv) |
| Suite Python V1 com 52 testes unitários e 5 de integração | 57/57 | [CSV](evidence/phase7/pytest-v1.csv) |
| Suite Python V2 com 40 testes unitários e 7 de integração | 47/47 | [CSV](evidence/phase7/pytest-v2.csv) |
| Testes de estatística e complementares | 4/4 e 8/8 | [Recibo](evidence/phase7/clean-validation.txt) |
| Reprocessamento e figuras da campanha original | 95 grupos, 45 comparações, matriz de 11 experiências, 8 PDF e 8 PNG | [Recibo](evidence/phase7/clean-validation.txt) · [Campanha original](../experiments/README.md) |
| Execução integral numa instalação limpa | Novo identificador `run-20261130T160525Z-42732cdc`, 33 874 medições, 231 linhas de segurança, quatro demonstrações auditadas e regressão 104/104 | [Recibo](evidence/phase7/clean-validation.txt) · [Processos](evidence/phase7/campaign-process-checks.csv) |

## Correções e reprodução

- Controller, Agent, demo CLI e script PowerShell escolhem V2, com V1 disponível por seleção explícita. A demonstração propaga a versão aos três processos. Os testes históricos de integração que dependem da V1 passam a indicá-la. As versões continuam fixas por processo e os testes de incompatibilidade verificam a ausência de downgrade automático.
- Os ficheiros de implementação criptográfica em `src/v1/` e `src/v2/` mantiveram o SHA-256. O diagnóstico N01 da Atividade 2 passou a refletir o código de saída real ao verificar a rejeição de uma palavra-passe incorreta.
- Na primeira tentativa da suite complementar, a pasta-pai de `--basetemp` faltava. Após a criação dessa pasta de trabalho, os oito testes passaram. Para processar e desenhar dados já exportados, usar `process_results.py` e `figures.py`. A auditoria de processos de `audit_run.py` requer o material de execução criado pela própria campanha. Os comandos de reprodução constam do [README](../README.md).
- A análise de sintaxe passou em 44 ficheiros Python e oito scripts PowerShell. A demonstração OpenSSL compilou e executou o auxiliar C# com a configuração entregue. A revisão verificou as fronteiras de configuração, o tratamento de erros e o uso de ligações locais e ficheiros relativos. O histórico de 179 ficheiros foi comparado por SHA-256, e os quatro resultados tabulares reconstruídos são idênticos aos originais.

## Segurança e limites verificados

E03B validou rejeição autenticada em 144 de 144 ocorrências V2, com zero entregas. A V1 rejeitou os 144 vetores desta amostra por erros de formato ou padding. Em TCP local, as duas versões completaram três diálogos cada com mensagens repetidas em registos legítimos e libertaram as portas. A V2 observou contadores coerentes. O arranque dos dois papéis foi recusado nas oito verificações de credenciais locais inconsistentes. O replay do mesmo registo em trânsito e a ausência de prova durante uma negociação já iniciada são cenários sem medição TCP nesta revisão. [Resultados complementares](../experiments/supplement.md)

A V1 conserva as limitações pedagógicas de ECB e da ausência de autenticação de registos. A V2 mantém a dependência da CA e do aprovisionamento, e o transporte RSA mantém a limitação de *forward secrecy*. A validação caracteriza o laboratório IPv4 local e os casos ensaiados.
