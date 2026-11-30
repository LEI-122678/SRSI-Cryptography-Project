# Especificação académica da V2

A V2 mantém o Controller como CA e dois Agents que comunicam diretamente por TCP IPv4 de loopback. É uma extensão da [especificação original](../../../activity_1_design/protocol_specification.md). Cada processo seleciona explicitamente V1 ou V2. A versão de fio é fixa para toda a ligação. Uma incompatibilidade causa rejeição, sem tentativa com outra versão.

## Registo e confiança

Cada Agent gera uma chave RSA 2048 no seu diretório V2 e exporta localmente a impressão digital SHA-256 do DER `SubjectPublicKeyInfo` (SPKI). O operador verifica a identidade e a proveniência dessa impressão digital por um meio administrativo de confiança e inscreve o par identidade–impressão digital na base local do Controller antes do primeiro pedido. O comando de autorização aceita uma repetição idêntica e recusa uma substituição. O Controller verifica o CN esperado, a assinatura RSA/SHA-256 do CSR e a impressão digital da chave que ele contém antes de emitir. As séries e certificados ficam no registo SQLite de emissões. O Agent confirma o certificado e sua chave, e usa uma raiz que já foi provisionada por via administrativa. A raiz devolvida no TCP deve coincidir em DER.

## Negociação autenticada

A única suite é `RSA2048-PSS-SHA256-OAEP-SHA256-HKDF-SHA256-AES128-GCM`. As operações PSS e OAEP usam MGF1-SHA-256. PSS usa 32 bytes de sal. Agent1 e Agent2 geram independentemente desafios aleatórios de 32 bytes. Agent1 gera também um identificador de sessão de 16 bytes aleatórios, em hexadecimal minúsculo. As partes verificam o certificado do par no papel esperado. [RFC 8017](https://www.rfc-editor.org/rfc/rfc8017)

1. Agent1 envia `CLIENT_HELLO` com sessão, suite, certificado e desafio. Agent2 valida o certificado e responde com os seus dados em `SERVER_HELLO`. Ambos constroem `T0`.
2. Agent1 gera um segredo mestre aleatório de 32 bytes. Cifra-o com a chave pública de Agent2, com label OAEP `ASCII("SRSI-V2/OAEP") || 00 || SHA256(T0)`. Produz o transcript `T` que inclui o envelope e assina-o. `CLIENT_AUTH` transporta envelope e assinatura.
3. Agent2 verifica a assinatura de Agent1 sobre `T` antes de abrir o envelope. Depois de recuperar o segredo, assina o mesmo `T` com o seu domínio e responde com `SERVER_AUTH`. Agent1 verifica a assinatura de Agent2.
4. Ambos produzem `F`, que inclui `T` e as duas assinaturas. Com `salt = SHA256(F)`, aplicam HKDF-SHA256 ao segredo mestre. Para cada direção textual `Agent1->Agent2` e `Agent2->Agent1`, derivam `traffic` (16 bytes), `nonce` (12 bytes) e `confirmation` (32 bytes). Para cada saída, `info = ASCII("SRSI-V2/HKDF/" + direção + "/" + finalidade) || 00 || SHA256(F)`. [RFC 5869](https://www.rfc-editor.org/rfc/rfc5869.html)
5. Agent1 envia `CLIENT_FINISH` com HMAC-SHA256 sobre `ASCII("SRSI-V2/confirm/Agent1") || 00 || F`, com a chave de confirmação da sua direção. Agent2 valida-o e envia `SERVER_FINISH` com a sua chave e domínio `SRSI-V2/confirm/Agent2`. Agent1 valida-o. Agent2 só liberta a sessão após enviar a sua confirmação e Agent1 só a liberta após a validar.

## Serialização

`C(x)` codifica um objeto em JSON ASCII com chaves ordenadas, sem espaços ou quebras de linha, separadores `,` e `:`, e números inteiros decimais. As estruturas assinadas são construídas localmente com os campos abaixo. Os campos binários são Base64 canónico, exceto sessão e impressões digitais, que são hexadecimais minúsculos. `00` significa um octeto nulo.

- `T0 = C({version: 2, session, suite, initiator: "Agent1", responder: "Agent2", client_certificate, server_certificate, client_challenge, server_challenge})`. As impressões digitais dos certificados são SHA-256 sobre DER X.509. Os desafios são Base64.
- `T = C({hello: Base64(T0), envelope: Base64(envelope)})`. A entrada PSS é `ASCII("SRSI-V2/sign/" + identidade) || 00 || T`. A ordem fixa dos papéis e o domínio por signatário impedem a reflexão e a troca de papel.
- `F = C({transcript: Base64(T), client_signature: Base64(sig1), server_signature: Base64(sig2)})`. As confirmações usam `F` com um domínio definido para o respetivo signatário.

## Registos cifrados e encerramento

AESGCM usa a chave de tráfego da direção e produz texto cifrado com tag de 16 bytes no fim. O nonce de 12 bytes é a base da direção em XOR com a codificação inteira sem sinal de 12 bytes, big-endian, do contador. Cada contador começa em zero e avança por registo. O AAD é `C({version: 2, session, source, destination, type, sequence})`. O recetor espera exatamente o próximo contador, sessão e direção, e só atualiza o seu contador após autenticar e validar o conteúdo. Cada chave tem um limite de 2²⁰ registos. O último número de sequência é reservado a controlo de fecho. A sessão termina quando atinge o limite, sem rotação automática.

Agent2 inicia o diálogo por turnos após a confirmação. `CLOSE` e `CLOSE_ACK` transportam um texto claro vazio autenticado com a direção e o contador correspondentes. Um fecho TCP sem a sequência de fecho autenticado é interrupção. Consultar [formatos e estados](protocol_format.md) e o [modelo de ameaças](threat_model.md).
