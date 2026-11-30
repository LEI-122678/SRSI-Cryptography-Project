# Resultados da validação

Ambiente observado em 30 de novembro de 2026: Python **3.14.3**, `cryptography` **50.0.2** e pytest **9.2.0**.

## Demonstrações finais

- **Windows PowerShell 5.1**, `run-20261130T143449Z-1a29a513`. **10 PASS, 0 FAIL**, 0,930 s. [Markdown](evidence/run-20261130T143449Z-1a29a513/validation_results.md) · [CSV](evidence/run-20261130T143449Z-1a29a513/validation_results.csv) · [Comandos](evidence/run-20261130T143449Z-1a29a513/commands.txt)
- **PowerShell 7**, `run-20261130T143450Z-2a62631c`. **10 PASS, 0 FAIL**, 1,055 s. [Markdown](evidence/run-20261130T143450Z-2a62631c/validation_results.md) · [CSV](evidence/run-20261130T143450Z-2a62631c/validation_results.csv) · [Comandos](evidence/run-20261130T143450Z-2a62631c/commands.txt)

Cada execução demonstrou três PID distintos, dois registos TCP, dois certificados de Agent emitidos com séries diferentes, verificação recíproca dos certificados, um envelope RSA de 256 bytes, seis mensagens recuperadas em ambos os sentidos e encerramento das ligações. Os tamanhos em UTF-8 foram 37, 29, 0, 52, 16 e 1008 bytes. O executável pôde voltar a abrir as duas portas de escuta depois da saída com código 0 dos três papéis. Cada diretório tem logs JSONL do Controller, de Agent1 e de Agent2, incluindo impressões digitais, validades e séries públicas. A [auditoria](evidence/reproducibility.txt) confirmou seis chaves RSA distintas, sem coincidências com as chaves públicas OpenSSL locais. Também confirmou identificadores de sessão e cifragens do mesmo texto distintos entre as duas execuções.

## Pytest

Foram executados **57 casos, todos PASS, com 0 FAIL e código de saída 0**. A suite tem 13 casos de certificados e persistência, 12 de criptografia e padding, 16 de formato, 11 de transporte e 5 de integração. Os testes de integração abriram sockets reais, lançaram processos independentes, testaram o reinício do Controller e verificaram a rejeição de uma raiz diferente na resposta. Os ensaios negativos verificaram a rejeição ou a não recuperação segundo o contrato de cada operação. [Saída sanitizada](evidence/test-20261130T143449Z-3a27d2ea/pytest.txt) · [Markdown](evidence/test-20261130T143449Z-3a27d2ea/validation_results.md) · [CSV](evidence/test-20261130T143449Z-3a27d2ea/validation_results.csv)

## Tentativas anteriores

Os logs estruturados mostram que o diálogo TCP também chegou ao fim nestas tentativas. Os relatórios foram preservados porque a orquestração ainda declarou falha na validação.

- `run-20261130T142951Z-d4ef7351`. A ligação de sondagem a uma porta já fechada demorou cerca de dois segundos a dar recusa no Windows. O limite de um segundo gerou `TimeoutError` no verificador. Foi introduzida a reabertura das portas como teste de libertação. [Resultado](evidence/run-20261130T142951Z-d4ef7351/validation_results.md)
- `run-20261130T143310Z-09e8d738` e `run-20261130T143311Z-2b8db6a5`. D01 falhou porque o PID de `Popen` correspondia ao lançador da `.venv` e diferia do PID reportado pelo Python que executava o papel. O verificador passou a confirmar um único PID real diferente por papel e a verificar separadamente a saída de cada subprocesso. As restantes nove verificações passaram nas duas tentativas. [Primeira tentativa](evidence/run-20261130T143310Z-09e8d738/validation_results.md) · [Segunda tentativa](evidence/run-20261130T143311Z-2b8db6a5/validation_results.md)
