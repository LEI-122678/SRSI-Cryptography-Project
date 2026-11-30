# Formato e máquina de estados da V2

O envelope de transporte usa um comprimento de 4 bytes big-endian seguido por JSON UTF-8 de 1 a 65 536 bytes. Cada objeto tem `version: 2`, `type` e exatamente os campos descritos. `sequence` é inteiro. Os outros campos são strings. O Base64 usa a forma canónica. Os objetos rejeitam campos duplicados, desnecessários ou com tipo incorreto. Os certificados e CSR em DER têm um limite de 4096 bytes após descodificação. Os desafios e HMAC têm 32 bytes e as assinaturas e envelopes RSA 2048 têm 256 bytes.

| Mensagem | Campos além de versão e tipo |
| --- | --- |
| `REGISTER_REQUEST` | `agent_id`, `csr` |
| `REGISTER_RESPONSE` | `agent_id`, `certificate`, `root` |
| `ERROR` | `code` igual a `request_rejected`, apenas para registo |
| `CLIENT_HELLO`, `SERVER_HELLO` | `session`, `suite`, `certificate`, `challenge` |
| `CLIENT_AUTH` | `session`, `envelope`, `signature` |
| `SERVER_AUTH` | `session`, `signature` |
| `CLIENT_FINISH`, `SERVER_FINISH` | `session`, `confirmation` |
| `ENCRYPTED_MESSAGE`, `CLOSE`, `CLOSE_ACK` | `session`, `source`, `destination`, `sequence`, `ciphertext` |

1. **Registo.** Um pedido e uma resposta ou erro genérico, depois fecho TCP. O Controller só emite após validar identidade, prova de posse e autorização SPKI.
2. **Negociação.** Nesta ordem, `CLIENT_HELLO → SERVER_HELLO → CLIENT_AUTH → SERVER_AUTH → CLIENT_FINISH → SERVER_FINISH`. Cada estado espera um único tipo de mensagem da versão configurada e da sessão em curso. O primeiro `CLIENT_HELLO` fornece o identificador. Não se aceitam dados da aplicação antes de completar as verificações.
3. **Aplicação.** Alternam registos `ENCRYPTED_MESSAGE`, com Agent2 a iniciar. Cada texto contém até 32 768 bytes UTF-8, incluindo zero bytes. Em cada direção a sequência tem de ser a esperada pelo recetor. O tipo, as identidades, a sessão e a sequência fazem parte do AAD. O texto só fica disponível após validar a tag e o UTF-8.
4. **Fecho.** Quem tem o turno envia `CLOSE` autenticado e espera `CLOSE_ACK` autenticado. O par valida antes de responder. Os dois consomem um número de sequência nas direções correspondentes. Só são aceites controlos com texto claro vazio.
5. **Erro.** Versão incompatível, estado inesperado, rejeição criptográfica, timeout ou truncamento durante a sessão causam fecho TCP. Os diagnósticos remotos de sessão ficam limitados ao efeito desse fecho. Não é oferecido um modo de renegociação ou fallback.
