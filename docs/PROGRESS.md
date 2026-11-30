# Registo de progresso

Atualizar este ficheiro no fim de cada sessão de trabalho e em todas as fases seguintes. Acrescentar entradas datadas com tarefas realizadas, decisões e respetiva justificação, comandos, problemas, soluções, resultados de validação e referências às evidências. O registo serve de base ao relatório académico em LaTeX. Registar apenas evidências que possam ser partilhadas.

## 2026-11-30 — Fase 1: preparação

### Tarefas realizadas e decisões

- A pasta aberta continha apenas os diretórios de trabalho `work/` e `outputs/`, ambos vazios. Foi usada como raiz do projeto.
- Foram analisadas as sete páginas do documento de apoio de Carlos Serrão, de novembro de 2024. A revisão confrontou texto extraído, imagens das quatro figuras e blocos de comandos. Os requisitos e as observações sobre o exemplo constam de [PROJECT_PLAN.md](PROJECT_PLAN.md). A atividade de programação é apenas enunciada na p. 7.
- Foram criados `README.md`, `.gitignore`, `docs/PROJECT_PLAN.md` e o presente registo. As três atividades ficaram em diretórios próprios. Os quatro ficheiros `.gitkeep` permitem conservar a estrutura vazia quando for versionada.
- Foi usado o Python local 3.14.3 com um ambiente isolado `.venv`, PowerShell no Windows e o Git local com ramo inicial `main`. O README indica como apontar o PyCharm para o interpretador do ambiente.
- Foram reservados diretórios ignorados para segredos e dados gerados. Os padrões cobrem, entre outros, ficheiros PEM, chaves de sessão, palavras-passe, ambientes e caches. Certificados públicos em CRT ou CER e chaves públicas em PUB podem ser revistos para versionamento.

### Comandos e problemas

- `Get-ChildItem -Force`, `Get-Item`, `Get-Command` e `Get-FileHash` permitiram inventariar a pasta, localizar as ferramentas e verificar o PDF. O SHA-256 do original foi confirmado antes e depois da leitura: `8476214A0721184E307E74887A33A16D6891AAB523641F0CB6336DE7E1857697`.
- `pdfinfo` identificou sete páginas. `pdftotext -enc UTF-8 -layout` falhou porque o executável não estava disponível. O runtime auxiliar do Codex executou `pdfplumber` para a extração de texto. `pdftoppm -r 130 -png` renderizou todas as páginas para inspeção visual.
- `python --version` e `py --version` falharam nos aliases WindowsApps. `Get-Command python -All` localizou o executável alternativo e `sys.executable` confirmou o Python local 3.14.3. O executável real foi usado com `-m venv .venv`. A confirmação no ambiente devolveu 3.14.3, `sys.prefix != sys.base_prefix` igual a `True` e pip 25.3.
- `git --version` devolveu `2.45.1.windows.1`. `openssl version` devolveu `OpenSSL 4.0.3 29 Sep 2026` para o executável e a biblioteca da CLI. `openssl req -help` e `openssl pkeyutl -help` foram consultados durante a leitura dos comandos.
- `git rev-parse --show-toplevel` confirmou que ainda não existia repositório. A primeira execução de `git init -b main` falhou por falta de permissão de escrita em `.git`. Foi concedida a permissão específica e a repetição do comando teve êxito.
- A primeira execução de `pip install cryptography pytest` devolveu `No matching distribution found`. Depois de obter acesso de rede, a instalação foi repetida com `--index-url https://pypi.org/simple`.

### Resultados da validação

- A instalação terminou com êxito. `pip freeze` gerou `requirements.txt` com `cryptography==50.0.2`, `pytest==9.2.0` e as sete dependências transitivas fixadas para o ambiente Windows usado. O pip pertence às ferramentas do ambiente virtual.
- `pip install --no-index -r requirements.txt` confirmou que as nove versões fixadas estavam satisfeitas no ambiente existente. `pip check` devolveu `No broken requirements found.`
- `pytest --version` devolveu `9.2.0`. `pytest -q -p no:cacheprovider work/test_environment.py` executou uma verificação temporária do isolamento do Python, das importações, das versões e do carregamento do backend OpenSSL de `cryptography`. Resultado: `1 passed`. O ficheiro temporário foi removido após a verificação.
- `git check-ignore` confirmou 13 caminhos que deviam ser ignorados, incluindo o ambiente virtual, chaves privadas e de sessão, palavras-passe e ficheiros de execução. Outros sete caminhos ficaram disponíveis para versionamento, incluindo a documentação, código Python e material público com as extensões previstas.
- `git status --short --branch --untracked-files=all`, `git symbolic-ref --short HEAD` e `git remote -v` confirmaram os ficheiros preparados e o repositório local com ramo inicial `main`, sem commits nem remotos.

### Próxima fase

Após indicação para avançar, consultar o enunciado integral e iniciar a Atividade 1 com os diagramas de sequência e as descrições dos três fluxos. A preparação terminou sem executar os comandos do protocolo ou criar material criptográfico.

## 2026-11-30 — Fase 2: Atividade 1, especificação e desenho

### Tarefas e ficheiros

- Confirmou-se com `Get-Location` e `git rev-parse --show-toplevel` que a raiz efetiva é a pasta aberta em `Documents/Codex/2026-11-30/vamos-iniciar-um-projeto-acad-mico`. `Get-ChildItem -Force` identificou apenas o PDF na pasta de referência do Ambiente de Trabalho. O inventário da raiz confirmou os documentos, o ambiente virtual e os diretórios preparados na Fase 1.
- Foram revistos o documento de apoio, este registo, o plano e o README. As pp. 1–4 foram renderizadas com `pdftoppm -f 1 -l 4 -r 130 -png` para confrontar diretamente topologia, direções e operações com as figuras 1–4.
- Criaram-se `activity_1_design/README.md`, `protocol_specification.md`, `cryptographic_notation.md`, `security_analysis.md` e `security_improvements.md` dentro da pasta da atividade. Em `activity_1_design/diagrams/` criaram-se `system_architecture`, `controller_setup`, `agent_setup` e `agent_communication`, cada um com fonte Mermaid `.mmd` e exportações `.svg` e `.pdf`.
- Atualizaram-se o README da raiz, o plano e o registo de progresso para refletir a conclusão da atividade e facilitar o acesso ao [dossiê da Atividade 1](../activity_1_design/README.md).

### Decisões técnicas

- Mantiveram-se a topologia, os papéis e a sequência das figuras. A disponibilização da raiz foi incluída na operação 5 do Controller, conforme o texto, e a entrega ao Agent na operação 8 do registo. O armazenamento do certificado emitido foi incluído na operação 7 do registo conforme a descrição textual.
- Usaram-se símbolos distintos para a chave de proteção local e a chave de sessão, e funções distintas para assinatura, verificação, cifragem e decifragem. A validade do certificado foi distinguida dos campos do CSR PKCS#10. O exemplo AES-128-ECB ficou identificado no ponto em que concretiza a função abstrata de cifragem simétrica.
- A análise discute a verificabilidade dos objetos assinados, a autenticação da arquitetura de confiança, a posse da chave no registo e na sessão, a confidencialidade condicional, a integridade e origem do tráfego, a repetição e o sigilo futuro. As melhorias ficaram num documento próprio. A variante com autenticação mútua TLS 1.3 é uma proposta para avaliação. A opção RSA-OAEP destina-se ao cenário em que a demonstração precisa de conservar o transporte RSA.

### Ferramentas, comandos e correções

- `node --version` e `npm.cmd --version` identificaram Node.js 24.16.0 e npm 11.13.0. O Mermaid CLI não estava disponível. Após autorização de acesso de rede, `npm.cmd install --prefix work/mermaid-render --ignore-scripts --no-audit --no-fund --save-exact @mermaid-js/mermaid-cli` instalou o Mermaid CLI 12.2.0 na pasta de trabalho ignorada pelo Git.
- A primeira execução do Chrome headless com a configuração padrão falhou. Para a renderização local dos diagramas, a configuração do Puppeteer indicou o executável Chrome já instalado e os argumentos `--no-sandbox`, `--disable-gpu` e `--disable-dev-shm-usage`. Testes locais com Chrome e Edge produziram SVG. Foi usado Chrome para as exportações finais.
- A opção `--pdfFit` foi rejeitada pela versão instalada. A consulta de `mmdc --help` confirmou que, sem formato de papel imposto, a exportação PDF ajusta a página ao diagrama. Comando usado para cada variante, com o nome e a extensão apropriados:

  ```powershell
  & ./work/mermaid-render/node_modules/.bin/mmdc.cmd -i <ficheiro.mmd> -o <ficheiro.svg-ou-pdf> -p work/mermaid-render/chrome-local.json -t neutral -b white
  ```

- A revisão visual inicial revelou linhas de vida a atravessar o texto. Ajustou-se o contorno branco das legendas, refez-se o esquema de arquitetura no arranjo triangular da figura 1 e removeram-se sombras que o navegador convertia em imagem no PDF das sequências. Foram novamente renderizadas e revistas as exportações definitivas.
- Em algumas invocações, o Chrome escreveu uma mensagem genérica do Windows sobre nome de utilizador ou palavra-passe. As invocações terminaram com código 0. As exportações definitivas foram geradas e verificadas individualmente.

### Validação e limites

- Foram confrontadas com as figuras as três ligações bidirecionais e as sequências de 5, 9 e 14 operações. Confirmaram-se a ordem, o emissor e destinatário das operações e a correspondência entre a numeração dos diagramas e o texto da especificação.
- Os quatro SVG foram abertos em Chrome com `node work/mermaid-render/inspect-svg.mjs` e os quatro PDF foram renderizados com `pdftoppm -r 100 -png -singlefile`. A inspeção visual das oito pré-visualizações confirmou legendas legíveis e setas visíveis. A verificação local com `pypdf` em `work/phase2-qa/validate_design.py` confirmou quatro PDF de uma página com texto extraível e caminhos vetoriais, sem imagens raster incorporadas. A mesma verificação confirmou as 34 ligações relativas nos oito ficheiros Markdown e a presença de todos os passos numerados nos formatos Mermaid, SVG e PDF.
- A revisão técnica confrontou a notação e as explicações com os RFC 2986, 5280, 5869, 8017 e 8446 e as publicações NIST SP 800-38A e 800-38D. O enunciado integral continua por confirmar. A atividade documenta o desenho e a análise, com validação funcional reservada às fases seguintes.
- `Get-FileHash` confirmou o SHA-256 do PDF original face ao registo da Fase 1. `git status --short --branch --untracked-files=all`, `git ls-files --cached` e `git remote` permitiram verificar o inventário, o índice vazio e a ausência de commits e remotos. As pastas das Atividades 2 e 3 contêm apenas os marcadores iniciais. A fase ficou limitada à documentação e renderização, sem gerar chaves ou certificados.

### Próxima fase

Após indicação para avançar, confirmar o enunciado integral e iniciar a Atividade 2 com a adaptação dos comandos a PowerShell e a validação manual da CA, do registo dos dois Agents e da comunicação.

## 2026-11-30 — Fase 3: Atividade 2, demonstração OpenSSL

### Tarefas e ficheiros

- `Get-Location`, `git rev-parse --show-toplevel` e `git status --short --branch` confirmaram a raiz na pasta aberta. Foram revistas as pp. 4–7 do PDF com `pdftoppm -f 4 -l 7 -r 110 -png`, bem como a especificação, a notação, a análise, as propostas, o plano e este registo.
- Prepararam-se `activity_2_openssl/openssl.cnf`, os scripts `run_demo.ps1`, `Common.ps1`, `Pki.ps1`, `Session.ps1` e `Validation.ps1`, e o adaptador `OpenSslAes.cs` para a API EVP. O estado local de cada execução ficou em `runtime/<id>/`, com `Controller/`, `Agent1/`, `Agent2/`, `exchange/` e `validation/`.
- Criaram-se o [README da atividade](../activity_2_openssl/README.md), o guia manual, as observações de segurança e a [síntese de resultados](../activity_2_openssl/validation_results.md). Atualizaram-se o README da raiz, o plano, este registo e a exclusão de evidências sensíveis no `.gitignore`.

### Decisões e adaptações

- Utilizaram-se RSA 2048 e SHA-256, validade de 1825 dias para a raiz e 365 dias para cada certificado de Agent. A validade foi aplicada na emissão, pois o CSR não define o período do certificado. O perfil da raiz tem `CA:TRUE, pathlen:0` e o dos Agents tem `CA:FALSE`. A política local aceitou apenas os sujeitos esperados `Agent1` e `Agent2`, com verificação explícita `req -verify` anterior a `ca`.
- O Controller e os Agents geraram PEM PKCS#8 cifrados diretamente com `genpkey`. `asn1parse` identificou PBES2, PBKDF2 com HMAC-SHA256 e 2048 iterações, e AES-256-CBC no PEM do Controller. As frases-passe foram geradas por `rand` e entregues por referência a ficheiros locais. As três entidades têm armazenamento próprio e simulam a troca via `exchange/` sob a mesma conta Windows.
- `rand -hex -out` e a normalização da saída evitaram as diferenças de codificação do redirecionamento em PowerShell. O RSA transportou exatamente 32 caracteres ASCII hexadecimais, sem BOM ou fim de linha, com `rsa_padding_mode:pkcs1` explícito. Os nomes das chaves públicas foram uniformizados. `verify -x509_strict -no-CApath -no-CAstore -CAfile` usou apenas a raiz indicada, e `x509 -subject -nameopt RFC2253` suportou a comparação local do CN.
- A CLI `enc -K` do PDF passaria o valor da chave como argumento. Para evitar essa exposição, o AES-128-ECB foi executado em memória pela API EVP da DLL OpenSSL descoberta junto da CLI. `openssl base64 -A` tratou a representação em trânsito. O ensaio com chave privada RSA incorreta devolveu código 0 e uma saída diferente da chave. O resultado é compatível com a rejeição implícita do fornecedor padrão, pelo que o teste usa igualdade de bytes e guarda o código realmente observado.

### Execução e resultados

- A CLI `C:\Program Files\OpenSSL-Win64\bin\openssl.exe` e a DLL adjacente são da instalação OpenSSL 4.0.3. Foram executados `powershell.exe -NoProfile -ExecutionPolicy Bypass -File activity_2_openssl/scripts/run_demo.ps1` em Windows PowerShell 5.1.26100.10068 e `& ./activity_2_openssl/scripts/run_demo.ps1` em PowerShell 7.6.9. A opção de execução da primeira invocação teve âmbito de processo.
- A execução `run-20261130T140923Z-d8870ec3` e a execução `run-20261130T140951Z-8efa8338` concluíram **22 PASS e 0 FAIL cada**. Os comandos `version`, `rand`, `genpkey`, `pkey`, `asn1parse`, `req`, `ca`, `x509`, `verify`, `pkeyutl` e `base64`, as operações EVP e os códigos de saída constam de `evidence/<id>/commands.txt`.
- Foram verificadas a autoassinatura e a correspondência da raiz à chave RSA, as assinaturas de ambos os CSR, os perfis, as validades e as séries distintas dos dois certificados de Agent (`01` e `02`). Cada Agent validou a cadeia do par com a sua cópia da raiz. O envelope RSA teve 256 bytes e as cópias da chave de sessão foram iguais em cada execução.
- Foram recuperadas byte a byte todas as mensagens A, B e C, incluindo os tamanhos de 2 a 451 bytes, caracteres portugueses, espaços e quebras de linha. Os cinco ensaios negativos tiveram o resultado esperado. Três blocos repetidos produziram três blocos cifrados iguais em ECB. As tabelas Markdown e CSV, as impressões digitais dos certificados públicos e os SHA-256 das mensagens fictícias estão em `evidence/<id>/`.

### Validação final e limites

- A auditoria comparou as duas execuções e confirmou material RSA e de sessão novo. Procurou os valores das frases-passe e das chaves de sessão e cabeçalhos de chave privada nas evidências públicas. Verificou também a ausência de argumentos com esses valores no registo. A saída pública está em `activity_2_openssl/evidence/reproducibility.txt`.
- `git check-ignore` confirmou 11 exemplos de caminhos ignorados e 11 elegíveis. `Get-FileHash` confirmou o SHA-256 anterior do PDF. O Git continua sem commits, remotos ou entradas no índice. As verificações de Markdown resolveram as ligações relativas e a análise sintática PowerShell aceitou os blocos do guia. A Atividade 3 contém apenas os marcadores iniciais.
- Os testes comprovam o funcionamento da demonstração e ilustram os limites do protocolo original. A validação da cadeia e do CN não substitui a autenticação da sessão. O ECB não protege contra adulteração ou repetição e o transporte RSA não dá sigilo futuro. As propostas da Atividade 1 continuam a ser opções para avaliação.

### Próxima fase

Após nova indicação, definir como a Atividade 3 vai reproduzir os fluxos validados em Python com `cryptography` e confirmar no enunciado o âmbito da implementação.

## 2026-11-30 — Fase 4: Atividade 3, implementação V1

### Distribuição revista da Atividade 2

- O inventário do ZIP legado confirmou 225 entradas de ficheiro, das quais 190 sob `runtime/`. A inspeção inventariou nomes e tipos sem extrair segredos. O ficheiro deixou de estar visível na raiz após essa inspeção. A execução desta fase não o moveu nem eliminou. Os resultados experimentais nos diretórios locais mantiveram-se disponíveis.
- Adicionou-se a exclusão do nome do ZIP legado ao `.gitignore` e confirmou-se a exclusão de `runtime/` com `git check-ignore`. O README da Atividade 2 documenta o caráter descartável das chaves e a limitação de guardar frases-passe adjacentes ao PEM. `scripts/export_review.py openssl <destino>` gerou um ZIP revisto com 35 ficheiros da lista de inclusão e `--verify` verificou os nomes, CRC e conteúdo. O ZIP revisto foi guardado em `outputs/activity_2_openssl_review.zip`.

### Implementação e decisões

- Foram revistos o PDF de apoio e os documentos das Atividades 1 e 2, o plano e este registo. `Get-FileHash` confirmou o SHA-256 original e a p. 7 foi inspecionada com `pdftoppm`.
- Criaram-se `controller.py` e `agent.py`, módulos comuns para PKI, armazenamento, CLI, formato e TCP, e módulos `v1/session.py` e `v1/messaging.py`. O Controller e os Agents usam RSA 2048, PKCS#8 cifrado, X.509 e SHA-256. A raiz tem 1825 dias e os certificados de Agent têm 365 dias. A identidade do Controller persiste e o SQLite conserva as séries e o histórico de emissão. Um Agent provisiona localmente a raiz e rejeita a entregue no TCP se for diferente.
- O TCP usa apenas endereços IPv4 de loopback, JSON UTF-8 com prefixo de 4 bytes e Base64 para binários. O tamanho do frame é limitado a 64 KiB, o texto é limitado a 32 KiB e o prazo de receção abrange o frame completo. A V1 envia uma chave de sessão nova em RSAES-PKCS1-v1_5 como 32 caracteres hexadecimais ASCII e usa AES-128-ECB, PKCS#7 e Base64. A execução automatizada fornece frases-passe aleatórias por pipe anónimo e as chaves de sessão ficam em memória.
- Foram acrescentados `demo.py`, `run_tests.py`, os dois scripts PowerShell, `pytest.ini`, cinco módulos de testes e cinco documentos da atividade. Atualizaram-se o README da raiz, o plano e este registo. As dependências instaladas já eram suficientes.

### Execução, problemas e resultados

- `& ./activity_3_python/scripts/run_tests.ps1` correu a suite completa em Python 3.14.3 e `cryptography` 50.0.2. Foram executados **57 casos com 57 PASS e 0 FAIL**. A suite cobre criptografia, PKI, armazenamento, protocolo, TCP fragmentado e integração em processos independentes.
- `powershell.exe -NoProfile -ExecutionPolicy Bypass -File activity_3_python/scripts/run_demo.ps1` e `& ./activity_3_python/scripts/run_demo.ps1` deram **10 PASS e 0 FAIL** cada. As execuções finais foram `run-20261130T143449Z-1a29a513` (0,930 s) e `run-20261130T143450Z-2a62631c` (1,055 s). Cada uma recuperou seis mensagens em ambos os sentidos, validou dois certificados e confirmou o fecho dos recursos TCP.
- Na primeira tentativa de demonstração, a sondagem de uma porta já fechada excedeu um segundo no Windows. O teste passou a confirmar a reabertura das portas. Duas tentativas seguintes assinalaram a diferença entre o PID do lançador Windows da `.venv` e o PID de cada papel. Corrigiu-se a comparação de PID e manteve-se a verificação da saída de todos os processos. Os três relatórios de falha da validação e os logs foram preservados.
- A [página de resultados](../activity_3_python/validation_results.md) referencia as matrizes Markdown e CSV, os comandos, os dados públicos dos certificados e os logs sanitizados. A auditoria comparou seis chaves RSA da V1 com as seis chaves públicas de demonstrações OpenSSL e confirmou que são diferentes. O mesmo texto fictício cifrado em ECB produziu resultados diferentes nas duas sessões.

### Entrega e limites

- A auditoria verificou os ficheiros de chave cifrada, a ausência de ficheiros de chave de sessão, 10 caminhos ignorados e 6 elegíveis com `git check-ignore`, e a ausência de commits, remotos e entradas no índice. A validação final resolveu 87 ligações relativas e confirmou a sintaxe de sete blocos PowerShell da documentação da Atividade 3.
- `scripts/export_python_review.py <destino>` criou o ZIP da V1 em `outputs/activity_3_python_review.zip`. O modo `--verify` confirmou os 74 ficheiros, CRC e conteúdo. Uma inspeção adicional confirmou que ambos os arquivos excluem diretórios de execução, ambientes virtuais e formatos de chave privada.
- As propostas de segurança da Atividade 1 e o relatório LaTeX continuam para fases posteriores. A V1 tem os limites documentados de autenticação de sessão, integridade, repetição, sigilo futuro e isolamento sob a mesma conta do Windows.

## 2026-11-30 — Fase 5: extensão académica V2

### Especificação e implementação

- A especificação, o formato e estados, o modelo de ameaças, o guia e os resultados estão no [dossiê V2](../activity_3_python/docs/v2/README.md). A especificação antecedeu a implementação. Criaram-se os diagramas de registo autorizado, negociação, dados e fecho em Mermaid, SVG e PDF. Renderizaram-se com Mermaid CLI 12.2.0 e Chrome headless. As inspeções em Chrome e com `pdftoppm` confirmaram a legibilidade. `pypdf` confirmou um PDF vetorial de uma página por diagrama e a ordem das mensagens.
- A CLI comum aceita `--protocol v1` e `--protocol v2`. As versões usam codecs estritos e uma ligação que recebe outra versão é rejeitada. Os módulos V1 e os 57 testes originais mantiveram o conteúdo. Reutilizaram-se a PKI, o armazenamento e o framing TCP. A V2 usa o subdiretório `v2/` de cada armazenamento.
- `provisioning.py` implementa o registo administrativo SPKI SHA-256. `protocol.py` define os frames V2. `authentication.py`, `key_schedule.py` e `handshake.py` vinculam certificados, papéis, versão, suite, desafios e envelope à negociação, com RSA-PSS e OAEP usando SHA-256 e MGF1-SHA-256. Segredo mestre, chaves de tráfego, bases de nonce e chaves HMAC têm papéis distintos. O HMAC confirma as chaves antes de o diálogo aceitar aplicação.
- `session.py` e `messaging.py` usam AES-128-GCM com AAD e contadores independentes. O nonce tem 96 bits e usa XOR da base da direção com o contador. A receção avança só depois da autenticação e validação do conteúdo. O limite é de 2²⁰ registos por direção, com o último reservado ao fecho autenticado. A variante conserva RSA estático e não dá sigilo futuro.

### Execução e resultados

- `run_demo.ps1 -Protocol v2` foi executado sob Windows PowerShell 5.1 e PowerShell 7. As duas execuções finais passaram 13 de 13 verificações cada, em 1,536 s e 1,188 s. Cada uma provisionou dois Agents, validou a autenticação mútua e o HMAC, recuperou seis mensagens em TCP e fez fecho autenticado com libertação dos listeners. As duas execuções V2 preliminares também passaram e foram preservadas.
- `run_tests.ps1 -Suite v1`, `-Suite v2` e `-Suite all` registaram respetivamente 57, 47 e 104 PASS, todos com zero FAIL. Na V2 foram 40 unitários, 7 de integração e 29 negativos sobrepostos a essas categorias. Após a primeira suite de 44 casos V2, acrescentaram-se testes para a administração por CLI, para o fecho no limite e para o recetor V1 perante um frame V2. As matrizes preliminares e finais estão em `activity_3_python/evidence/v2/`. O utilizador comunicou a validação externa dos 57 testes V1 em Linux. As execuções desta fase decorreram no Windows com Python 3.14.3, `cryptography` 50.0.2 e pytest 9.2.0.
- A auditoria comparou seis chaves públicas RSA novas com 21 chaves locais das fases anteriores e confirmou sessões e chaves independentes. Verificou a ordem dos eventos de confirmação e dos contadores em cada log. Também confirmou, por SHA-256, 93 ficheiros históricos e o PDF original. As evidências incluem logs sanitizados, comandos, resultados Markdown e CSV, dados públicos dos certificados e a auditoria.

### Entrega

- Atualizaram-se o README da raiz, o README da Atividade 3, o plano e o exportador. A lista de inclusão de `scripts/export_python_review.py` criou um ZIP candidato de 150 ficheiros. A validação confirmou nomes, CRC e conteúdo, e o candidato substituiu `outputs/activity_3_python_review.zip` após essa verificação. Confirmou-se novamente o destino com `--verify`. O ZIP anterior de 74 ficheiros foi preservado em `work/phase5/`.
- O Git continua sem commits, remotos e entradas no índice. As chaves privadas, segredos, bases locais e relatórios brutos ficam nos diretórios `runtime/` ignorados. Os novos módulos e os relatórios sanitizados continuam elegíveis. O relatório final e a campanha experimental comparativa ficam para uma fase posterior.

## 2026-11-30 — Fase 6 · campanha comparativa

- A [metodologia](../experiments/methodology.md) foi escrita antes da recolha. As experiências usam chaves descartáveis e interfaces locais. Para adulteração, repetição, posse de chave e versão, separou-se a evidência de verificador/codec da evidência TCP legítima e dos testes defensivos de regressão. A impersonação completa e a reação TCP após adulteração ou repetição ficaram sem medição.
- O sistema CIM não devolveu dados do equipamento. Usaram-se o modelo do processador no registo do Windows e a memória visível por `GlobalMemoryStatusEx`. A recolha correu em Windows 11, Python 3.14.3, `cryptography` 50.0.2 e backend OpenSSL 4.0.3. Usaram-se sete tamanhos entre 16 e 32 768 B, 1000 repetições micro por configuração, 30 negociações e registos por versão, 100 medições TCP por par tamanho/versão e duas demonstrações completas por versão.
- `experiments/scripts/campaign.py` recolheu a execução `run-20261130T151517Z-1502bb63`. `process_results.py` processou 33 874 medições em 95 grupos, 45 diferenças e 231 linhas de observações E01–E11. O tratamento calcula média, mediana, desvio-padrão amostral, mínimo, máximo, P95 e IQR. `audit_run.py` recalculou as estatísticas independentemente e verificou o fecho das quatro demonstrações.
- Ambas as versões recuperaram 42/42 mensagens no E01. A V1 apresentou padrões ECB e processou a repetição da fixture. A V2 rejeitou 96/96 alterações na autenticação e conservou o contador perante repetição. A V1 observou 95 erros de padding e um erro de UTF-8. A validação X.509 foi comum e o transporte RSA conservou a limitação de sigilo futuro. Os detalhes e limites estão na [discussão](../experiments/discussion.md).
- A mediana da negociação foi 2,076 ms na V1 e 3,777 ms na V2. Aos 32 768 B, o RTT foi 0,958 ms e 0,879 ms, respetivamente. A diferença no tráfego de ida e volta foi 110 B em todas as configurações. Os resultados são descritivos.
- `figures.py` usou Matplotlib 3.10.8 de um interpretador local, sem modificar as dependências da aplicação. A primeira edição gráfica usava raster na matriz. A versão final usa retângulos vetoriais e todos os oito PDF foram verificados com `pypdf`. As oito figuras PNG têm 300 dpi e foram inspecionadas visualmente.
- `run_tests.py --suite all` e a repetição independente com `experiments/scripts/regression.py` registaram 104 PASS e 0 FAIL cada. Os quatro testes estatísticos da campanha passaram em execução própria. Confirmaram-se 53 ligações relativas e o conteúdo de 169 ficheiros das fases anteriores por SHA-256, incluindo os ZIP existentes e o código do protocolo. O PDF de apoio conservou o SHA-256 original.
- `experiments/scripts/export.py` gerou `outputs/experiments_review.zip` com 51 ficheiros da lista de inclusão pública. O modo `--verify` e a inspeção independente verificaram o inventário, os bytes, o CRC e a exclusão de artefactos privados. O ZIP da Atividade 3 foi validado novamente com os seus 150 ficheiros.

## 2026-11-30 — Fase 7 · revisão, validação e entrega

- Reviram-se as sete páginas do documento de apoio e os diagramas, exemplos de comandos e instruções das três atividades. A [matriz de rastreabilidade](REQUIREMENTS_TRACEABILITY.md) documenta as correspondências e separa a V2 e a campanha dos requisitos originais. O SHA-256 do PDF manteve-se `8476214a0721184e307e74887a33a16d6891aab523641f0cb6336de7e1857697`. Os 179 ficheiros históricos e módulos criptográficos registados no inventário prévio mantiveram os respetivos SHA-256.
- Controller, Agent, demonstração Python e script PowerShell passaram a usar V2 por omissão. O teste de integração V1 e a demonstração propagam a seleção aos processos. A revisão PowerShell corrigiu a mensagem de diagnóstico para respeitar o estado real da validação de palavra-passe N01. Não houve mudanças nos algoritmos. A análise estática confirmou a sintaxe de 44 ficheiros Python e oito scripts PowerShell. A execução OpenSSL exercitou o C# e a configuração.
- `python experiments/scripts/supplement.py` criou a execução independente `run-20261130T155954Z-2e6a6405`. Recolheu 288 vetores E03B, seis diálogos TCP E04B e oito arranques E05B. A V2 bloqueou os 144 vetores alterados. Em E04B, confirmaram-se entrega legítima, contadores da V2, fecho e reabertura das portas. Em E05B, confirmou-se a rejeição local antes do início da negociação em ambos os papéis. Replay em trânsito e ausência de prova durante a negociação não foram medidos. [Matriz e discussão](../experiments/supplement.md)
- A metodologia explicita chaves e certificados reutilizados, criação de segredos e agrupamento de medições por sessão, contagem ao nível da aplicação e débito de diálogo sequencial. Os resultados novos ficaram separados da campanha original.
- A cópia limpa em `work/phase7/clean/` recebeu uma `.venv` nova e as dependências fixadas. Repetiram-se os comandos de demonstração e os testes com material novo. Passaram 22 verificações OpenSSL, 10 da demo V1, 13 da demo V2, 57 testes V1, 47 V2, quatro de estatística e oito complementares. O primeiro comando da suite complementar teve cinco erros de configuração por falta do diretório pai de `--basetemp`. Depois de o criar, os oito testes passaram. Os comandos, avisos e resultados constam do [recibo](evidence/phase7/clean-validation.txt).
- Reprocessaram-se os dados históricos com `process_results.py` e reconstruíram-se as oito figuras com `figures.py`. Os CSV derivados e a matriz Markdown corresponderam byte a byte. A auditoria de processos sobre dados históricos esperava a pasta bruta excluída da cópia. Executou-se uma campanha integral nova com `run_campaign.ps1`, que produziu `run-20261130T160525Z-42732cdc` e validou a auditoria completa, com 104 testes na regressão final.
- A [checklist](DELIVERY_CHECKLIST.md) e o [inventário de ficheiros elegíveis](COMMIT_CANDIDATES.txt) descrevem a entrega. Antes das exportações, copiaram-se os ZIP anteriores para `work/phase7/previous-zips/`. As ferramentas de exportação validam inventário, conteúdos e CRC. A revisão de exclusões confirmou chaves, credenciais, ZIP, caches, ambientes e dados de execução fora do inventário. O Git permaneceu sem commits, entradas no índice ou remotos. O documento de apoio foi mantido fora da distribuição. [Material para o relatório](REPORT_MATERIAL.md)

## 2026-11-30 — Publicação no GitHub

- Confirmaram-se a raiz do projeto, a branch `main`, a ausência de commits e remotos e o Git 2.45.1.windows.1. Foi usado o GitHub CLI portátil 2.106.0, verificado por SHA-256. A autenticação confirmou a conta `LEI-122678`. O titular autorizou a visibilidade pública e a identidade Git existente.
- Antes do primeiro commit, compararam-se os ficheiros elegíveis e o índice com os 279 caminhos do inventário da Fase 7. Inspecionaram-se o diff integral, os conteúdos de texto, os metadados e conteúdos dos artefactos PDF e os metadados PNG. Os seis alertas a rever correspondiam a marcadores PEM usados em verificações, à referência a uma credencial de execução e a um pedido de introdução de palavra-passe. A revisão não encontrou chaves privadas, segredos de sessão, credenciais, caminhos pessoais nos ficheiros, bases de execução, arquivos de revisão ou documentos privados no índice. Os 179 ficheiros históricos conferidos mantiveram o SHA-256. Mantiveram-se os 12 espaços finais presentes em dois registos históricos de certificados.
- Atualizou-se o README para o ISCTE e para o ano letivo 2026/2027, com reprodução e resultados históricos identificados. Reforçaram-se as exclusões para bases de dados, `.envrc` e o PDF do professor. Duas execuções posteriores ao inventário, num total de 16 ficheiros, permaneceram na máquina e foram excluídas através de `.git/info/exclude`. A configuração Git local passou a preservar as terminações de linha originais. O relatório académico, os ZIP e os materiais de execução ficaram fora do commit.
- O primeiro commit, `574808c67165eca898c31994af905a37ef18c764`, publicou 279 ficheiros na branch `main` em 30 de novembro de 2026, às 20:55 UTC. O comando de criação do GitHub CLI recebeu HTTP 502 ao consultar o perfil. A criação através da API autenticada para a conta confirmada foi bem-sucedida, com `auto_init=false`. Confirmou-se que o remoto estava vazio antes do push e que a referência remota correspondia ao commit local. [Repositório público](https://github.com/LEI-122678/SRSI-Cryptography-Project)
- A página pública devolveu HTTP 200. Confirmaram-se a renderização do README pelo GitHub, os 279 caminhos remotos e o acesso direto a exemplos dos diagramas PDF e SVG e dos gráficos PNG e PDF. O clone independente, feito por HTTPS sem credenciais, confirmou os bytes do inventário e resolveu as 254 ligações relativas existentes nesse commit.
- No clone, criou-se uma `.venv` com Python 3.14.3 e instalaram-se `requirements.txt` e `experiments/requirements-figures.txt`. O `pip check` terminou sem incompatibilidades. `run_tests.py --suite all` registou 57/57 testes V1 e 47/47 V2 na execução `test-all-20261130T205852Z-d5c7dedb`. A execução conjunta de `experiments/tests/test_statistics.py` e `experiments/tests/test_supplement.py` registou 4/4 e 8/8. Obtiveram-se 116/116 no total. A demonstração OpenSSL e a campanha de desempenho mantêm os valores históricos apresentados no README e não foram repetidas na publicação. Os limites de interpretação dos ensaios complementares continuam descritos na [metodologia](../experiments/supplement.md).
