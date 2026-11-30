# Projeto de Criptografia — SRSI

Projeto da unidade curricular de **Segurança em Redes e Sistemas de Informação**, ISCTE — Instituto Universitário de Lisboa, 2026/2027. O objetivo é especificar, implementar e avaliar um protocolo de comunicação segura. O Controller atua como autoridade certificadora, emite os certificados dos Agents e estabelece a base de confiança. Os Agents validam o certificado do par, negociam um segredo e comunicam diretamente por TCP de loopback.

## Atividades

1. **Especificação e desenho.** Arquitetura, registo e comunicação do protocolo original, com diagramas editáveis e vetoriais. [Atividade 1](activity_1_design/README.md)
2. **Demonstração com OpenSSL.** PKI, transporte RSA e cifragem das mensagens, com comandos manuais e demonstração automatizada. [Atividade 2](activity_2_openssl/README.md)
3. **Implementação em Python.** A **V1** reproduz RSA PKCS#1 v1.5 e AES-ECB. A **V2**, selecionada por omissão, acrescenta inscrição autorizada, autenticação mútua com RSA-PSS, RSA-OAEP, HKDF, confirmação HMAC e registos AES-GCM com contadores autenticados. [Atividade 3](activity_3_python/README.md)

## Instalar e executar

Pré-requisitos em Windows: Python 3.14, PowerShell e OpenSSL de 64 bits com a respetiva DLL `libcrypto`. A demonstração foi validada com OpenSSL 4.0.3. Executar na raiz do projeto.

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe -m pip check

powershell.exe -NoProfile -ExecutionPolicy Bypass -File activity_2_openssl/scripts/run_demo.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File activity_3_python/scripts/run_demo.ps1 -Protocol v1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File activity_3_python/scripts/run_demo.ps1 -Protocol v2

& .\.venv\Scripts\python.exe activity_3_python/src/run_tests.py --suite all
& .\.venv\Scripts\python.exe -m pytest experiments/tests
```

Se `python` abrir o alias da Microsoft Store, usar o executável Python instalado para criar a `.venv`. Para reproduzir as experiências e gerar as figuras, instalar as dependências de `experiments/requirements-figures.txt` no mesmo ambiente e seguir os [comandos da campanha](experiments/README.md#reproduzir).

## Resultados históricos e limites

- **22/22** verificações OpenSSL e **116/116** testes Python, incluindo **57/57** V1, **47/47** V2, **4/4** de estatística e **8/8** complementares. [Validação e evidências](docs/FINAL_VALIDATION.md)
- **33 874** medições de desempenho, **231** observações de segurança e **95** grupos estatísticos. A campanha incluiu **11** experiências principais e **3** complementares. Os resultados brutos, tabelas e figuras estão em `experiments/results/`. [Resultados experimentais](experiments/README.md) · [Complementos](experiments/supplement.md)
- A V1 revela padrões em ECB e carece de autenticação dos registos e de proteção contra repetição. A V2 depende da CA e do aprovisionamento de confiança. O transporte RSA estático de ambas as versões carece de sigilo futuro. Os resultados caracterizam o laboratório local. [Modelos e limitações](activity_3_python/docs/v2/threat_model.md) · [Discussão experimental](experiments/discussion.md)

A [rastreabilidade dos requisitos](docs/REQUIREMENTS_TRACEABILITY.md) relaciona as atividades com o documento de apoio académico.
