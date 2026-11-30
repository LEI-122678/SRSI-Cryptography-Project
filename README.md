# Projeto de Criptografia — SRSI

Projeto da unidade curricular de **Segurança em Redes e Sistemas de Informação (SRSI)**, no **ISCTE — Instituto Universitário de Lisboa**, ano letivo 2026/2027.

O objetivo é especificar, implementar e avaliar um protocolo de comunicação segura. O Controller atua como autoridade certificadora (CA) e emite os certificados dos Agents. Cada Agent regista-se junto do Controller. Os Agents validam os certificados do par, estabelecem um segredo de sessão e trocam mensagens diretamente por TCP.

## Organização

- [Atividade 1 — Especificação e desenho](activity_1_design/README.md) — arquitetura, protocolo original, diagramas, análise de segurança e propostas.
- [Atividade 2 — Demonstração com OpenSSL](activity_2_openssl/README.md) — reprodução em PowerShell, guia manual e resultados dos ensaios.
- [Atividade 3 — Protocolos V1 e V2 em Python](activity_3_python/README.md) — Controller e Agents sobre TCP, demonstrações e testes.
- [Campanha experimental V1–V2](experiments/README.md) — metodologia, segurança, desempenho e figuras.
- [Plano do projeto](docs/PROJECT_PLAN.md) e [registo de progresso](docs/PROGRESS.md).

O documento de apoio é o *Support Document for “Cryptography Project”*, de Carlos Serrão, novembro de 2024. A análise por página e os pontos a confirmar no enunciado integral constam do plano.

## Configuração no Windows

Usar PowerShell na raiz do projeto, Python 3.14, Git e OpenSSL. A versão exata de cada ferramenta usada na preparação consta do registo de progresso.

```powershell
python --version
git --version
openssl version
python -m venv .venv  # apenas numa primeira configuração
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe -m pytest --version
```

Se o comando `python` resolver para um alias do Windows que falha, usar o caminho para o executável Python instalado no comando de criação do ambiente. No PyCharm, abrir a raiz como projeto e escolher `.venv/Scripts/python.exe` como interpretador existente. Os comandos que invocam o interpretador do ambiente diretamente dispensam a ativação da sessão.

## Demonstrações e testes

Executar na raiz em PowerShell. A Atividade 2 usa a CLI OpenSSL e a DLL `libcrypto` da mesma instalação de 64 bits. As demonstrações Python usam TCP IPv4 de loopback e diretórios de execução novos.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File activity_2_openssl/scripts/run_demo.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File activity_3_python/scripts/run_demo.ps1 -Protocol v1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File activity_3_python/scripts/run_demo.ps1
& .\.venv\Scripts\python.exe activity_3_python/src/run_tests.py --suite all
& .\.venv\Scripts\python.exe -m pytest experiments/tests
```

A V2 é a versão por omissão. Usa registo por SPKI autorizado, RSA-PSS, OAEP, confirmação HMAC, AES-GCM e contadores autenticados. A V1 reproduz RSA PKCS#1 v1.5 e AES-ECB. Nas execuções manuais, usar `--protocol v1` nos três papéis ao reproduzir essa versão. Consultar os guias da [V1](activity_3_python/implementation_guide.md) e da [V2](activity_3_python/docs/v2/implementation_guide.md).

## Experiências e entrega

Para reproduzir a campanha completa e gerar as figuras, executar na raiz do projeto:

```powershell
& .\.venv\Scripts\python.exe -m pip install -r experiments/requirements-figures.txt
powershell.exe -NoProfile -ExecutionPolicy Bypass -File experiments/scripts/run_campaign.ps1
& .\.venv\Scripts\python.exe experiments/scripts/supplement.py
```

O script de campanha cria uma execução com um identificador novo. O script de complementos gera resultados separados. Os CSV, tabelas e gráficos estão em `experiments/results/`. Cada atividade tem a sua pasta de evidências. [Guia das experiências](experiments/README.md)

### Resultados históricos validados

- **22/22** verificações OpenSSL. [Validação final](docs/FINAL_VALIDATION.md)
- **116/116** testes automatizados Python, dos quais **57/57** V1, **47/47** V2, **4/4** de estatística e **8/8** complementares. [Recibo da validação](docs/evidence/phase7/clean-validation.txt)
- **33 874** medições de desempenho, **231** observações da campanha principal e **95** grupos estatísticos. A campanha incluiu **11** experiências principais de segurança e a revisão acrescentou **3** experiências complementares. [Campanha principal](experiments/README.md) · [Complementos](experiments/supplement.md)

- [Rastreabilidade](docs/REQUIREMENTS_TRACEABILITY.md)
- [Validação final](docs/FINAL_VALIDATION.md)
- [Checklist e inventário da entrega](docs/DELIVERY_CHECKLIST.md)
- [Material para o relatório](docs/REPORT_MATERIAL.md)

O projeto é um laboratório académico. A V1 carece de integridade dos registos e controlo de replay. A V2 continua dependente de provisionamento de confiança e RSA estático, sem sigilo futuro. Uma única conta Windows dá separação por diretórios, com as mesmas permissões da conta. A execução destina-se a loopback e dados fictícios.

## Ficheiros de execução

Guardar chaves, palavras-passe, ficheiros com segredos e outros dados de execução nos diretórios ignorados `private/`, `secrets/` ou `runtime/`. Antes de cada commit, rever os ficheiros a adicionar. Certificados públicos em `.crt` ou `.cer` e chaves públicas em `.pub` podem ser versionados quando se destinarem a ser publicados e tiverem sido revistos.
