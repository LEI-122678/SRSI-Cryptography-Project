# Especificação do protocolo original

Baseada nas figuras 1 a 4 e nas operações descritas nas pp. 1–4 do documento de apoio de Carlos Serrão (novembro de 2024). As pp. 4–7 dão exemplos de concretização manual.

## Notação criptográfica

| Símbolos | Significado |
| --- | --- |
| `C`, `A`, `A1`, `A2`, `ID(X)` | Controller, Agent genérico, dois Agents e identificador de uma entidade |
| `K_pub(X)`, `K_priv(X)` | Par de chaves RSA da entidade `X` |
| `S_store(X)`, `S_session` | Segredo local de armazenamento e segredo de sessão. O PDF usa `S_K` nos dois contextos |
| `Cert(X, Y)`, `TBS(X, Y)` | Certificado de `X` emitido por `Y` e respetiva parte assinada, com sujeito, emissor, validade e chave pública do sujeito |
| `CSR(A)`, `CRI(A)` | Pedido de certificação e parte assinada, com versão, sujeito, chave pública e atributos |
| `Sign(sk, x)`, `Verify(pk, x, sig)` | Assinar os dados `x` com a chave privada e verificar a assinatura com a chave pública |
| `Enc_asym`, `Dec_asym` | Cifrar com a chave pública do destinatário e decifrar com a sua chave privada |
| `Enc_sym`, `Dec_sym` | Cifrar e decifrar simetricamente com o segredo como primeiro argumento |
| `W`, `M_i`, `T_i` | Envelope RSA, mensagem em claro e texto cifrado. O índice `i` tem função descritiva |

O PDF representa a assinatura como operação sobre o digest. `Sign` abstrai o hash e o esquema de codificação próprios da assinatura. O CSR não contém o período de validade que a CA atribui ao certificado. Base64 é apenas a codificação usada no transporte do texto cifrado. [RFC 8017](https://www.rfc-editor.org/rfc/rfc8017.html#section-7) · [RFC 5280](https://www.rfc-editor.org/rfc/rfc5280.html#section-4.1) · [RFC 2986](https://www.rfc-editor.org/rfc/rfc2986.html#section-4)

## Arquitetura do sistema

![Arquitetura com o Controller ligado a ambos os Agents, que comunicam diretamente](diagrams/system_architecture.svg)

- **Controller (`C`).** Autoridade certificadora central. Valida a assinatura de cada pedido, certifica a associação declarada entre identidade e chave pública e devolve o certificado emitido com o certificado raiz. Armazena a sua chave privada cifrada, o certificado raiz e os certificados que emite. A validação da identidade declarada carece de um procedimento próprio.
- **Agent 1 (`A1`).** Regista-se, mantém a sua chave privada cifrada, o certificado emitido e a raiz. No fluxo da figura 4, inicia a troca de certificados, gera a chave de sessão e protege-a para entrega ao Agent 2. Recebe a primeira mensagem cifrada e pode enviar mensagens de resposta.
- **Agent 2 (`A2`).** Tem as mesmas responsabilidades de registo e armazenamento do Agent 1. No fluxo ilustrado, recupera a chave de sessão com a sua chave privada e envia a primeira mensagem cifrada. Ambos os Agents detêm a chave de sessão durante a comunicação. O PDF deixa em aberto a sua persistência e eliminação, bem como a retenção dos certificados recebidos do par e das mensagens.

Durante o registo, cada Agent envia o seu CSR ao Controller e recebe dois certificados. Depois do registo, o par troca diretamente certificados, a chave de sessão cifrada e mensagens cifradas. O Controller constitui a referência de confiança comum para os certificados do par. A chave privada do Controller e as chaves privadas dos Agents permanecem dentro do domínio local de cada entidade.

As três caixas do diagrama representam domínios locais de execução e confiança. As setas atravessam a fronteira entre entidades e representam tráfego de rede. O modelo de análise admite observação e interferência nesse tráfego. Confiar na raiz é uma decisão local de cada Agent. O PDF descreve a sua disponibilização e envio, mas deixa em aberto a autenticação da distribuição, a política de registo e as garantias do transporte.

## Inicialização do Controller

![Sequência das cinco operações de inicialização do Controller](diagrams/controller_setup.svg)

1. **Gerar o par RSA.** O Controller gera `K_pub(C)` e `K_priv(C)` com uma fonte de aleatoriedade criptográfica. A chave pública integra o certificado raiz. A chave privada permite assiná-lo e emitir certificados para os Agents. A figura deixa em aberto o tamanho do módulo e os parâmetros concretos.
2. **Proteger a chave privada.** O Controller gera um segredo aleatório local `S_store(C)` e cifra a representação de `K_priv(C)` com `Enc_sym(S_store(C), K_priv(C))`. A finalidade é proteger a chave em repouso. O mecanismo de cifragem, o armazenamento do segredo de proteção e o procedimento de desbloqueio ficam em aberto.
3. **Armazenar a chave privada cifrada.** O Controller guarda localmente o resultado da operação 2. Quando precisar de assinar, tem de poder aceder à chave privada através de um procedimento local de desbloqueio. A segurança em repouso depende de o segredo se manter protegido.
4. **Gerar o certificado autossinado.** O Controller define `TBS(C, C)` com `ID(C)` como sujeito e emissor, a validade e `K_pub(C)`. Aplica `Sign(K_priv(C), TBS(C, C))` para produzir `Cert(C, C)`. O certificado contém a parte assinada, o identificador do algoritmo e a assinatura.
5. **Guardar e disponibilizar a raiz.** O Controller guarda `Cert(C, C)` e torna-o disponível aos Agents. O certificado contém informação pública. Para o aceitar como âncora de confiança, um Agent precisa de conhecer a origem autêntica da raiz. A operação 8 do registo representa o envio da raiz junto com o certificado emitido.

## Inicialização dos Agents

![Sequência das nove operações de registo de um Agent](diagrams/agent_setup.svg)

A sequência é executada por cada Agent. O identificador genérico `A` representa `A1` ou `A2`.

1. **Gerar o par RSA.** O Agent gera `K_pub(A)` e `K_priv(A)` localmente. A chave pública identifica o par no pedido. A chave privada assina o CSR e, para o Agent 2 no fluxo ilustrado, decifra a chave de sessão recebida.
2. **Proteger a chave privada.** O Agent gera o segredo local `S_store(A)` e aplica `Enc_sym(S_store(A), K_priv(A))`. Esse segredo tem a finalidade de proteger a chave em repouso e é distinto de `S_session`.
3. **Armazenar a chave privada cifrada.** O Agent guarda localmente a forma cifrada. A recuperação para assinar ou decifrar é uma operação local e depende do acesso ao segredo de proteção.
4. **Criar o CSR.** O Agent constrói `CRI(A)` com o sujeito associado a `ID(A)`, `K_pub(A)` e os atributos aplicáveis, e produz `Sign(K_priv(A), CRI(A))`. O pedido `CSR(A)` inclui os dados assinados, o algoritmo e a assinatura. O PDF inclui validade na descrição conceptual do pedido. Em PKCS#10, o período de validade é definido no certificado emitido. [RFC 2986, secção 4](https://www.rfc-editor.org/rfc/rfc2986.html#section-4)
5. **Enviar o CSR.** O Agent envia `CSR(A)` ao Controller. O Controller recebe a chave pública dentro do pedido. As chaves privadas e os segredos de proteção permanecem locais.
6. **Verificar o pedido.** O Controller lê `CRI(A)`, obtém `K_pub(A)` e verifica a assinatura com `Verify(K_pub(A), CRI(A), assinatura)`. Só após verificação bem-sucedida usa essa chave na emissão. A assinatura prova controlo da chave privada correspondente no momento da criação do pedido. A autorização de `ID(A)` e a atualidade do pedido exigem verificações adicionais. [RFC 2986, secção 4](https://www.rfc-editor.org/rfc/rfc2986.html#section-4)
7. **Emitir e armazenar o certificado.** O Controller constrói `TBS(A, C)` com sujeito `ID(A)`, emissor `ID(C)`, validade e `K_pub(A)`. Assina esses dados com `K_priv(C)` e guarda `Cert(A, C)`.
8. **Devolver os certificados.** O Controller envia `Cert(A, C)` e `Cert(C, C)` ao Agent. A assinatura do primeiro pode ser verificada com `K_pub(C)`. Aceitar a raiz recebida como genuína depende de como a sua autenticidade é estabelecida.
9. **Guardar os certificados.** O Agent conserva `Cert(A, C)` para o apresentar ao par e `Cert(C, C)` para validar certificados de outros Agents. A chave privada fica no armazenamento local da operação 3.

## Comunicação entre Agents

![Sequência das catorze operações de comunicação entre Agent 1 e Agent 2](diagrams/agent_communication.svg)

As operações 1–4 estabelecem as referências de chave pública. As operações 5–8 transportam a chave de sessão. As operações 9–14 ilustram o envio de mensagens nos dois sentidos. Os passos abaixo mantêm os agentes, a ordem e a numeração da figura 4.

1. **Agent 1 envia o certificado.** Envia `Cert(A1, C)` ao Agent 2. O certificado associa `ID(A1)` a `K_pub(A1)` por assinatura do Controller.
2. **Agent 2 envia o certificado.** Envia `Cert(A2, C)` ao Agent 1. O certificado associa `ID(A2)` a `K_pub(A2)` e fornece a chave pública para a operação 6.
3. **Agent 1 valida o certificado do Agent 2.** Usa `K_pub(C)`, obtida de `Cert(C, C)`, para verificar a assinatura que cobre `TBS(A2, C)`. A associação à CA só é fiável se a raiz local for autêntica.
4. **Agent 2 valida o certificado do Agent 1.** Usa a sua cópia de `Cert(C, C)` para verificar a assinatura sobre `TBS(A1, C)`. O texto manda validar a assinatura nas operações 3 e 4. O fluxo deixa em aberto as regras de identidade, validade e revogação e o tratamento em caso de falha. A sequência de sucesso pressupõe verificação bem-sucedida.
5. **Agent 1 gera a chave de sessão.** Produz `S_session` com aleatoriedade criptográfica. A secção conceptual deixa o tamanho em aberto. O exemplo manual usa 128 bits.
6. **Agent 1 cifra a chave de sessão.** Extrai `K_pub(A2)` do certificado validado e calcula `W = Enc_asym(K_pub(A2), S_session)`. A figura não fixa o esquema de preenchimento RSA.
7. **Agent 1 envia a chave cifrada.** Transmite `W` ao Agent 2. A mensagem contém a chave em forma cifrada. A operação não inclui assinatura, identificação de sessão ou desafio.
8. **Agent 2 recupera a chave.** Calcula `Dec_asym(K_priv(A2), W)`. Se o texto cifrado for válido e se destinar a essa chave, o resultado é `S_session`. A decifragem não autentica a origem de `W`.
9. **Agent 2 cifra a primeira mensagem.** Constrói o texto claro `M_1` e calcula `T_1 = Enc_sym(S_session, M_1)`. O exemplo manual concretiza esta operação com AES-128-ECB.
10. **Agent 2 envia a primeira mensagem cifrada.** Transmite `T_1` ao Agent 1. O exemplo usa Base64 para representar os bytes cifrados.
11. **Agent 1 decifra a primeira mensagem.** Calcula `M_1 = Dec_sym(S_session, T_1)`. O fluxo original não prevê uma etiqueta criptográfica de autenticação para verificar antes da aceitação.
12. **Agent 1 cifra uma mensagem no sentido inverso.** Usa a mesma chave para calcular `T_n = Enc_sym(S_session, M_n)` sobre uma mensagem `M_n`. O índice distingue mensagens na descrição.
13. **Agent 1 envia a mensagem cifrada.** Transmite `T_n` ao Agent 2. O PDF descreve a repetição do fluxo para múltiplas mensagens.
14. **Agent 2 decifra a mensagem.** Aplica `Dec_sym(S_session, T_n)` para recuperar `M_n`. O protocolo exemplifica recuperação de texto e deixa em aberto a deteção de alteração e repetição.

## Análise de segurança

O modelo admite um adversário de rede capaz de observar, alterar ou repetir tráfego. A assinatura protege os campos assinados do CSR e do certificado. No CSR, prova posse da chave no momento da assinatura, mas um pedido antigo continua verificável. A validação de um certificado depende da origem da raiz, da autorização do sujeito pela CA e da comparação com a identidade esperada pelo Agent. Uma assinatura válida pode persistir depois da expiração ou revogação. A validação deve considerar validade temporal, finalidade e política de revogação. [RFC 5280](https://www.rfc-editor.org/rfc/rfc5280.html#section-6)

A cifragem das chaves em repouso depende do algoritmo, das permissões e da proteção do segredo de desbloqueio. O transporte RSA protege o segredo de sessão sob as condições do esquema e da chave do destinatário, mas a cifragem com chave pública não prova a identidade do emissor. O fluxo carece de prova de posse mútua ligada à sessão e de confirmação autenticada. Com RSA estático, o comprometimento posterior da chave privada do destinatário põe em risco sessões gravadas. [RFC 8017](https://www.rfc-editor.org/rfc/rfc8017.html#section-7) · [RFC 8446](https://www.rfc-editor.org/rfc/rfc8446.html#appendix-E.1)

No exemplo manual, ECB produz blocos cifrados iguais para blocos em claro iguais sob a mesma chave e não autentica os registos. Padding e formato válidos não garantem integridade. O fluxo carece de um mecanismo autenticado para vincular registos à sessão e distinguir uma repetição de um registo legítimo. [NIST SP 800-38A](https://csrc.nist.gov/pubs/sp/800/38/a/final)

## Melhorias propostas

- **Confiança e armazenamento.** Provisionar a raiz por via autenticada ou confirmar a impressão digital por canal independente. Autorizar identificadores antes da emissão e definir rotação, revogação, armazenamento cifrado e acesso separado ao material de desbloqueio.
- **Negociação e autenticação.** Definir parâmetros interoperáveis para OAEP e PSS, usar desafios novos e autenticar uma transcrição canónica com identidades, papéis, versão e contexto. Confirmar a chave antes de aceitar dados e derivar chaves por direção e finalidade com HKDF. [RFC 8017](https://www.rfc-editor.org/rfc/rfc8017.html) · [RFC 5869](https://www.rfc-editor.org/rfc/rfc5869.html)
- **Registos.** Usar AES-GCM com nonces únicos por chave e autenticar o identificador de sessão, a direção e a sequência. Num transporte ordenado, validar o contador esperado e avançar o estado após autenticação. A renovação de chaves deve impedir o reaproveitamento de nonces quando o contador reinicia. [NIST SP 800-38D](https://csrc.nist.gov/pubs/sp/800/38/d/final)
- **Sigilo futuro.** Uma alternativa a avaliar é TLS 1.3 com certificados mútuos, acordo efémero autenticado e sem 0-RTT. A eliminação do segredo efémero contribui para o sigilo futuro. A aplicação pode continuar a precisar de detetar operações repetidas entre sessões. [RFC 8446](https://www.rfc-editor.org/rfc/rfc8446.html)

A implementação distingue a [V1](../activity_3_python/protocol_format.md), que reproduz o exemplo, e a [V2](../activity_3_python/docs/v2/specification.md), que implementa parte destas propostas.
