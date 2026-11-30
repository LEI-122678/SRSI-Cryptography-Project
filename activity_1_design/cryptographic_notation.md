# Notação criptográfica

A notação usa a chave como primeiro argumento. As expressões dos diagramas têm o mesmo significado que as da [especificação](protocol_specification.md).

| Símbolo | Significado | Correspondência com o PDF |
| --- | --- | --- |
| `C`, `A`, `A1`, `A2` | Controller, Agent genérico, Agent 1 e Agent 2 | Controller, Agent, Agent1 e Agent2 |
| `ID(X)` | Identificador de uma entidade `X` | Entidade com índice `ID` |
| `K_pub(X)` | Chave pública RSA de `X` | Chave pública com índice `pub` |
| `K_priv(X)` | Chave privada RSA de `X` | Chave privada com índice `priv` |
| `S_store(X)` | Segredo simétrico local para proteger a chave privada de `X` | `S_K` nas figuras 2 e 3 |
| `S_session` | Segredo simétrico que o Agent 1 gera para a comunicação | `S_K` na figura 4 |
| `Cert(X, Y)` | Certificado de `X` emitido e assinado por `Y`. A raiz é `Cert(C, C)` | `Cert` com sujeito em baixo e emissor em cima |
| `TBS(X, Y)` | Parte a assinar do certificado, incluindo sujeito, emissor, validade e chave pública do sujeito | Campos do certificado abrangidos pela assinatura |
| `CSR(A)`, `CRI(A)` | Pedido de certificação do Agent e parte do pedido abrangida pela assinatura | `Req` do Agent dirigido ao Controller |
| `H(x)` | Digest produzido pela função de hash sobre os dados `x` | `hash(...)` |
| `Sign(sk, x)`, `Verify(pk, x, sig)` | Criação da assinatura com a chave privada `sk` e verificação com a chave pública `pk`. A verificação devolve sucesso ou falha | A assinatura é representada esquematicamente por `E(hash(...), K_priv)` |
| `Enc_asym(pk, x)`, `Dec_asym(sk, y)` | Cifragem assimétrica com a chave pública do destinatário e decifragem com a chave privada correspondente | `E(S_K, K_pub)` e `D(..., K_priv)` |
| `Enc_sym(k, x)`, `Dec_sym(k, y)` | Cifragem e decifragem simétricas com o segredo partilhado ou local `k` | `E(..., S_K)` e `D(..., S_K)` |
| `W` | Chave de sessão cifrada para o Agent 2 | Resultado de `E(S_K, K_pub)` na figura 4 |
| `M_i`, `T_i` | Mensagem em claro e respetivo texto cifrado, com índice ilustrativo `i` | `M` ou `M_n` e o resultado de `E(M_i, S_K)` |

## Precisões técnicas

- Uma assinatura RSA usa um esquema próprio de codificação, assinatura e verificação. A notação `E(hash(...), K_priv)` do PDF é uma simplificação. A cifragem RSA tem outro objetivo e usa a chave pública do destinatário para proteger os dados. `Sign` recebe os dados a assinar e abstrai o hash e a codificação aplicáveis. [RFC 8017, secções 7 e 8](https://www.rfc-editor.org/rfc/rfc8017.html#section-7)
- O PDF usa `S_K` em operações com finalidades distintas. `S_store(X)` representa um segredo de armazenamento local e `S_session` a chave partilhada entre os Agents. O índice `i` de `M_i` identifica a mensagem na descrição e a figura não o define como contador de rede.
- O objeto X.509 inclui campos adicionais, como número de série e informação associada ao algoritmo de assinatura. A validade é um intervalo. O CSR PKCS#10 descreve versão, sujeito, chave pública e atributos na parte assinada. O período de validade do certificado atribuído pelo emissor não faz parte dessa estrutura de base. [RFC 5280, secção 4.1](https://www.rfc-editor.org/rfc/rfc5280.html#section-4.1), [RFC 2986, secção 4](https://www.rfc-editor.org/rfc/rfc2986.html#section-4)
- Base64 é uma codificação do texto cifrado no exemplo manual. A confidencialidade depende da cifragem, da chave e do modo de operação.
