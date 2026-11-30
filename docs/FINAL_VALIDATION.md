# Validação final

Os resultados abaixo referem-se a execuções em Windows com OpenSSL 4.0.3, Python 3.14.3, `cryptography` 50.0.2 e pytest 9.2.0. A instalação limpa das dependências passou em `pip check`.

| Verificação | Resultado | Evidência |
| --- | --- | --- |
| OpenSSL | 22/22 | [Verificações](evidence/phase7/openssl.csv) |
| Demonstrações Python | V1 10/10 e V2 13/13 | [V1](evidence/phase7/demo-v1.csv) · [V2](evidence/phase7/demo-v2.csv) |
| Suites Python | V1 57/57, com 5 de integração. V2 47/47, com 7 de integração | [V1](evidence/phase7/pytest-v1.csv) · [V2](evidence/phase7/pytest-v2.csv) |
| Testes estatísticos e complementares | 4/4 e 8/8, num total de 116/116 testes Python com as duas suites | [Recibo](evidence/phase7/clean-validation.txt) |
| Reprocessamento da campanha original | 95 grupos, 45 comparações, matriz de 11 experiências e 8 figuras em PDF e PNG | [Dados e figuras](../experiments/README.md) · [Recibo](evidence/phase7/clean-validation.txt) |
| Campanha reproduzida em ambiente limpo | 33 874 medições, 231 linhas de segurança, quatro demonstrações auditadas e regressão 104/104 | [Recibo](evidence/phase7/clean-validation.txt) · [Auditoria dos processos](evidence/phase7/campaign-process-checks.csv) |

## Limitações e ocorrências

- **E03B.** A V2 rejeitou os 144 vetores alterados na autenticação, sem entrega. A V1 rejeitou os seus 144 vetores por erros de UTF-8 ou padding. Estes erros de formato não garantem integridade.
- **E04B e E05B.** Em TCP local, ambas as versões completaram três diálogos, aceitaram mensagens legítimas com texto repetido e libertaram as portas. As oito verificações de credenciais inconsistentes foram rejeitadas antes da negociação. O replay do mesmo registo em trânsito e a ausência de prova durante uma negociação já iniciada ficaram por medir. [Metodologia e dados](../experiments/supplement.md)
- **Âmbito.** A V1 carece de autenticação de registos. A V2 depende da CA e da autorização inicial. O transporte RSA estático de ambas as versões carece de sigilo futuro. A campanha local e sequencial produz comparações descritivas. [Discussão](../experiments/discussion.md)
- **Reprodução.** A primeira tentativa dos testes complementares teve cinco erros de configuração por falta do diretório pai da pasta temporária. Após corrigir a preparação, os oito testes passaram. Os resultados brutos exportados permitem reconstruir tabelas e figuras. A auditoria dos processos requer os artefactos de execução produzidos por uma campanha nova. [Recibo](evidence/phase7/clean-validation.txt)
