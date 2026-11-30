# Material para o relatório académico

## Objetivo, requisitos e arquitetura

Demonstrar como uma autoridade certificadora local estabelece confiança entre dois Agents e como estes negociam um segredo e comunicam diretamente. O Controller tem a chave e o certificado da CA. Cada Agent gera a sua chave, cria um pedido CSR, obtém um certificado e valida a identidade do par antes de trocar mensagens. A demonstração usa três processos e portas IPv4 de loopback. A raiz é distribuída previamente. [Requisitos originais e provas](REQUIREMENTS_TRACEABILITY.md)

- **Atividade 1.** Descrever a arquitetura e as três sequências de inicialização e comunicação. Diagramas em Mermaid, SVG e PDF. [Especificação e quatro figuras](../activity_1_design/README.md)
- **Atividade 2.** Reproduzir as operações manuais de CA, CSR, validação, transporte e cifragem com OpenSSL. Os scripts PowerShell automatizam o guia manual. O auxiliar C# chama a libcrypto para AES e evita colocar a chave na linha de comandos. A validade do certificado é definida na emissão e a assinatura do CSR é verificada explicitamente. [Guia manual](../activity_2_openssl/implementation_guide.md) · [22 verificações](evidence/phase7/openssl.csv)
- **Atividade 3.** Implementar o protocolo em Python com `cryptography`, enquadramento de comprimento e JSON/Base64 sobre TCP, validação de certificados e demonstrações repetíveis. [Código e execução](../activity_3_python/README.md)

## Fundamentação e decisões

**V1.** Reproduz o transporte de segredo RSA PKCS#1 v1.5 e AES-ECB com padding. A validação X.509 vincula a chave pública à identidade segundo a CA. A recuperação do segredo pelo Agent2 no fluxo legítimo não constitui uma prova bilateral dedicada de posse. O modo ECB conserva padrões e o protocolo não autentica os registos nem controla a repetição.

**V2.** Extensão do projeto. Autoriza o registo por impressão digital SPKI previamente associada à identidade, assina o contexto da negociação com RSA-PSS, transporta o segredo com OAEP, usa HKDF-SHA-256 para chaves direcionais e confirma a sessão com HMAC. AES-GCM autentica o conteúdo e os dados associados. Os contadores e a validação de contexto vinculam o registo à direção, à sessão e à ordem esperada. A V2 passou a ser a opção por omissão e a V1 permanece disponível para reprodução. [Especificação](../activity_3_python/docs/v2/specification.md) · [Modelo de ameaças](../activity_3_python/docs/v2/threat_model.md)

## Metodologia e segurança

A campanha principal `run-20261130T151517Z-1502bb63` produziu 33 874 medições de desempenho, 231 linhas de segurança e 95 grupos estatísticos. Foi executada em Windows 11 via TCP IPv4 local num Intel Core i7-12700H. As operações de geração de chave RSA produzem novos pares. Grupos de micro-operações e negociações reutilizam material conforme a configuração. Sessões TCP com segredos novos são independentes ao nível do diálogo, e mensagens da mesma sessão permanecem agrupadas. O tráfego medido inclui JSON, Base64 e prefixos do protocolo. O débito representa diálogo sequencial. [Metodologia completa](../experiments/methodology.md) · [Auditoria](../experiments/evidence/run-20261130T151517Z-1502bb63/audit.txt)

- **Funcionamento e padrão ECB.** E01 recuperou 42/42 mensagens em cada versão. E02 observou sete dos oito blocos V1 iguais ao primeiro e zero duplicações entre blocos de dados V2 na amostra.
- **Adulteração.** E03 teve 95 erros de padding e um UTF-8 na V1, e 96 rejeições de autenticação na V2. E03B teve 96 erros UTF-8 e 48 de padding na V1, e 144 rejeições autenticadas na V2. Nenhum vetor alterado foi entregue nos dois ensaios. A rejeição acidental por formato na V1 depende da amostra e do padrão de alteração.
- **Repetição e prova de posse.** E04 observou duplicação na V1 e três rejeições locais na V2. E04B mediu três diálogos por versão e 18 entregas legítimas de texto repetido por versão. Todas as portas foram libertadas. E05 distinguiu validação X.509 e verificação da prova PSS. E05B recusou oito arranques com credenciais inválidas em Agent1 e Agent2. A negociação sem a chave da identidade apresentada e o replay de um registo durante TCP ficaram sem medição.
- **Outros controlos.** E06 e E07 caracterizam a autorização de registo e a validação da CA, prazo, identidade e assinatura. E08–E10 caracterizam separação de contexto, fecho e versão. E11 recuperou o segredo com a chave RSA correspondente em três repetições por versão, consistente com a ausência de sigilo futuro. [Matriz de resultados](../experiments/results/tables/run-20261130T151517Z-1502bb63/security_matrix.md) · [Complementos](../experiments/supplement.md)

## Desempenho observado

- Mediana do registo com emissão: 10,662 ms na V1 e 9,536 ms na V2.
- Negociação: mediana 2,076 ms e 3,777 ms, P95 3,498 ms e 5,641 ms, na mesma ordem. As seis derivações HKDF V2 tiveram mediana de 0,031 ms no microbenchmark.
- Eco de 32 768 B: RTT mediano de 0,958 ms e 0,879 ms. Débito útil mediano de 65,24 MiB/s e 71,13 MiB/s.
- Ida e volta para mensagens de 16 B: 298 B e 408 B no nível da aplicação. Sobrecarga observada de 110 B por ida e volta entre as versões. Os custos de TCP/IP ficaram fora da medição.

[Medições brutas](../experiments/results/raw/run-20261130T151517Z-1502bb63/performance.csv) · [Estatísticas](../experiments/results/processed/run-20261130T151517Z-1502bb63/statistics.csv) · [Comparações](../experiments/results/tables/run-20261130T151517Z-1502bb63/performance_delta.csv)

## Testes, problemas e conclusões

OpenSSL passou 22 de 22 verificações. As demonstrações V1 e V2 passaram 10 e 13 verificações. As suites Python passaram 57 e 47 casos. Passaram ainda 4 testes estatísticos e 8 complementares. As correções finais explicitaram a versão nos processos da demo, tornaram a V2 a omissão, condicionaram o diagnóstico de palavra-passe ao resultado real e reforçaram as exclusões dos ZIP. Durante a instalação limpa, repetir os testes complementares com a pasta temporária criada resolveu o único erro de preparação da suite. [Validação e evidência](FINAL_VALIDATION.md)

A V2 acrescentou controlos que foram observados no laboratório, com negociação mediana mais longa e mais bytes por registo. A comparação é descritiva, numa máquina, e parte das observações partilha sessões. A validade da CA e do aprovisionamento continua determinante. Ambas as versões usam transporte RSA estático e as permissões do ambiente local permanecem uma fronteira de confiança. Para trabalho futuro, o desenho documenta acordo de chaves efémero autenticado e gestão do ciclo de vida de certificados. [Discussão](../experiments/discussion.md) · [Propostas](../activity_1_design/security_improvements.md)

## Figuras e referências

Os diagramas da Atividade 1 estão em `activity_1_design/diagrams/`. Para a comparação, os PDF vetoriais e PNG de 300 dpi estão em `experiments/results/figures/run-20261130T151517Z-1502bb63/`. A ordem dos oito nomes é `01-negociacao`, `02-latencia`, `03-cifragem`, `04-decifragem`, `05-debito`, `06-overhead`, `07-distribuicao` e `08-matriz`. [Ligações para os 16 ficheiros](../experiments/README.md#figuras)

- Carlos Serrão, *Support Document for “Cryptography Project”*, novembro de 2024, pp. 1–7 e figuras 1–4. Material letivo.
- IETF. [RFC 2986, pedidos PKCS#10](https://www.rfc-editor.org/rfc/rfc2986) · [RFC 5280, PKI X.509](https://www.rfc-editor.org/rfc/rfc5280) · [RFC 8017, PKCS#1](https://www.rfc-editor.org/rfc/rfc8017) · [RFC 5869, HKDF](https://www.rfc-editor.org/rfc/rfc5869)
- NIST. [SP 800-38A, modos de cifragem de blocos](https://csrc.nist.gov/pubs/sp/800/38/a/final) · [SP 800-38D, GCM](https://csrc.nist.gov/pubs/sp/800/38/d/final)
- OpenSSL Project. [Documentação de comandos](https://docs.openssl.org/4.0/man1/) · PyCA. [Documentação de cryptography](https://cryptography.io/en/50.0.2/)
