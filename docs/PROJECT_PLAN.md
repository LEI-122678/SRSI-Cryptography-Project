# Plano do projeto

## Fonte e âmbito

Carlos Serrão, *Support Document for “Cryptography Project”*, novembro de 2024, 7 páginas. Os requisitos abaixo são os que se conseguem identificar no documento de apoio. O enunciado integral, os critérios de avaliação, o formato de entrega e quaisquer requisitos adicionais ficam por confirmar.

## Arquitetura do sistema

A figura 1 (p. 1) apresenta o Controller ligado aos Agents para estabelecer confiança e os Agents ligados entre si para trocar mensagens. O Controller é a autoridade certificadora. Gera e protege a sua chave privada, disponibiliza o seu certificado raiz e valida os pedidos de certificação. Cada Agent mantém a sua própria chave privada, o seu certificado e o certificado raiz. Depois do registo, os pares trocam e validam os certificados, estabelecem uma chave simétrica e trocam mensagens diretamente. O par Agent1 e Agent2 ilustra o fluxo entre dois dos vários Agents.

## Requisitos identificados no PDF

### Atividade 1 — Especificar e desenhar um protocolo seguro (pp. 1–4)

- Representar as interações em diagramas de sequência e descrever as operações de cada interação.
- **Controller (fig. 2, pp. 1–2).** Gerar um par RSA, cifrar a chave privada com um segredo aleatório e guardá-la localmente. Gerar, guardar e disponibilizar um certificado autossinado com identificação, validade e chave pública do Controller.
- **Registo dos Agents (fig. 3, pp. 2–3).** Cada Agent gera um par RSA, cifra e guarda a sua chave privada e envia um pedido de certificado assinado com a própria chave. O Controller verifica a assinatura do pedido com a chave pública nele contida, extrai essa chave, emite e guarda um certificado com sujeito, emissor, validade e chave pública, e devolve-o juntamente com o seu certificado raiz. O Agent guarda ambos.
- **Comunicação entre Agents (fig. 4, pp. 3–4).** Os Agents trocam os certificados e cada um valida o do par usando a chave pública da raiz. O Agent1 gera uma chave simétrica aleatória, cifra-a com a chave pública do Agent2 e envia-a. O Agent2 recupera-a com a sua chave privada. O Agent2 envia a primeira mensagem cifrada ao Agent1. O fluxo prossegue com mensagens cifradas e decifradas nos dois sentidos.

### Atividade 2 — Demonstrar o protocolo com OpenSSL (pp. 4–7)

- **CA (p. 4).** O exemplo pressupõe um `openssl.cnf` válido. Prepara `private/`, `certs/`, `newcerts/`, `crl/`, um `index.txt` vazio e um `serial` iniciado em `01`, usando `mkdir`, `touch` e `echo`. Usa `openssl req -new -x509` com `v3_ca` para criar a chave do Controller e a raiz, com 1825 dias no exemplo.
- **Registo (p. 5).** Usa `openssl req -new` para gerar a chave e o CSR do Agent, `openssl req -noout -text` para inspecionar o pedido, `openssl ca` com `policy_anything` e `-infiles` para emitir o certificado, e `openssl x509 -noout -text` para o inspecionar. O Agent recebe o certificado emitido e a raiz. Repetir o registo para os dois participantes da demonstração.
- **Chave de sessão (p. 6).** Verificar os dois certificados com `openssl verify -CAfile`, obter 16 bytes aleatórios em hexadecimal com `openssl rand -hex 16`, extrair a chave pública do Agent2 com `openssl x509 -pubkey` e transportar a chave de sessão usando `openssl pkeyutl -encrypt` e `-decrypt`.
- **Mensagens (p. 7).** O exemplo usa `openssl aes-128-ecb` com `-e`/`-d`, `-K` e `-base64` para ir de `M.txt` a `M.enc` e recuperar o texto, primeiro de Agent2 para Agent1, depois no sentido inverso com outras mensagens.

### Atividade 3 — Implementar com uma biblioteca criptográfica (p. 7)

- Implementar os processos Controller e Agent com uma biblioteca criptográfica. O PDF remete os pormenores desta atividade para fora do seu âmbito.
- Python e `cryptography` são escolhas do projeto. O documento deixa em aberto o transporte, a interface e o formato das mensagens. Confirmar o enunciado antes de fixar essas escolhas.

## Observações sobre os comandos e a especificação

- A criação de ficheiros com `touch`, as aspas tipográficas, os comandos repartidos em várias linhas e a escrita de ficheiros terão de ser adaptados a PowerShell. A CA pressupõe secções, extensões e caminhos coerentes em `openssl.cnf`. A criação de `crl/` no exemplo prepara um diretório.
- A descrição conceptual inclui validade no pedido (pp. 2 e 5), mas o CSR PKCS#10 habitual não tem um período de validade de certificado. A opção `-days 365` aparece no comando de criação do CSR. A ajuda local de `openssl req` associa `-days` ao certificado. A validade deve ser estabelecida na emissão. Em p. 5, `-noout -text` inspeciona o CSR. A verificação explícita da assinatura, pedida no texto, usa `-verify`.
- Em p. 6, a extração escreve `agent2key.pub`, mas a cifragem lê `agent2_key.pub`. O texto da decifragem refere `agent.key` e o comando usa `agent2.key`. Uniformizar nomes e caminhos por Agent antes da demonstração.
- Nas pp. 6–7, `sk.key` contém uma representação hexadecimal da chave e o exemplo de `-K` contém um valor literal ilustrativo. A demonstração deverá usar o valor efetivamente gerado, tratar a quebra de linha do ficheiro e evitar expor o segredo em evidências. Base64 codifica o texto cifrado para transporte.
- O documento representa assinaturas de forma esquemática com a notação de cifragem de um hash pela chave privada. Usar operações próprias de assinatura e verificação de CSR e certificados.

## Fases de desenvolvimento e tecnologias

0. **Preparação.** Windows, PowerShell, Python com `.venv`, Git local, dependências fixadas e documentação de trabalho.
1. **Atividade 1.** As sequências, os dados trocados e as condições de validação estão documentados no [dossiê de especificação e desenho](../activity_1_design/README.md). A confirmação do enunciado integral continua pendente.
2. **Atividade 2.** Reprodução em OpenSSL e PowerShell concluída com validação em duas execuções. O [dossiê da Atividade 2](../activity_2_openssl/README.md) contém a configuração, a sequência manual, os scripts e as evidências públicas.
3. **Atividade 3.** A [V1 em Python](../activity_3_python/README.md) reproduz o protocolo original. A [extensão V2](../activity_3_python/docs/v2/README.md) acrescenta autorização SPKI, autenticação e confirmação da sessão, OAEP, HKDF e AES-GCM. Ambas usam CLI e três processos TCP de loopback.
4. **Campanha experimental.** A [Fase 6](../experiments/README.md) reuniu observações de segurança E01–E11, microbenchmarks, medições TCP, figuras e regressão para apoiar o relatório académico posterior.
5. **Revisão e entrega.** A Fase 7 reuniu a [rastreabilidade académica](REQUIREMENTS_TRACEABILITY.md), os [ensaios complementares](../experiments/supplement.md), a [validação final](FINAL_VALIDATION.md) e o [inventário de entrega](DELIVERY_CHECKLIST.md). V2 é a opção por omissão. O relatório permanece para uma fase posterior, com [material preparado](REPORT_MATERIAL.md).

## Critérios de validação propostos para o projeto

- **Especificação.** Os três diagramas de sequência e as respetivas descrições permitem seguir a inicialização da CA, o registo e a comunicação. Identificam quem gera, guarda, envia e valida cada elemento.
- **Demonstração manual.** A raiz é criada, dois CSR têm assinaturas verificáveis, os certificados emitidos são verificáveis com essa raiz, os Agents recuperam a mesma chave de sessão e o conteúdo recuperado coincide com o original nos dois sentidos.
- **Implementação programática.** A demonstração automatizada cobre o registo de dois Agents e mensagens nos dois sentidos. Usar testes negativos para entradas inválidas conforme o desenho aprovado, por exemplo, um CSR com assinatura inválida ou um certificado de outra CA.

## Possíveis melhorias de segurança

As opções abaixo são propostas para avaliação em fases posteriores. A sua adoção depende do enunciado e da necessidade de reproduzir o exemplo.

- Distribuir a raiz por um canal autenticado ou confirmar a sua impressão digital fora de banda. Autorizar a identidade no registo, pois a assinatura do CSR demonstra posse da chave apresentada.
- Validar identidade esperada, cadeia, validade e finalidade dos certificados. Vincular a identidade à sessão mediante prova de posse da chave privada e confirmação de chave. A troca de certificados, por si só, permite apresentar um certificado público copiado.
- Avaliar RSA-OAEP com parâmetros explícitos se o transporte RSA for mantido, ou acordo de chaves efémero autenticado para obter sigilo futuro. O exemplo de `pkeyutl` deixa o padding implícito.
- Adotar cifragem autenticada, como AES-GCM, com nonces únicos por chave e proteção contra repetição. O ECB do exemplo revela padrões e não autentica a mensagem.
- Definir armazenamento e permissões das chaves privadas, evitar segredos em argumentos e registos e avaliar renovação e revogação de certificados.
