# Formato do protocolo TCP V1

Cada mensagem tem um prefixo de **4 bytes**, inteiro sem sinal em ordem de rede, seguido exatamente pelo número indicado de bytes de JSON UTF-8. O comprimento do corpo tem de estar entre 1 e **65 536 bytes**. A receção repete `recv` até completar cada parte, sujeita a um prazo comum para o frame. Uma ligação fechada antes de qualquer byte do prefixo é EOF, enquanto o fecho durante o prefixo ou o corpo é um frame incompleto.

O objeto JSON inclui `version` igual ao inteiro `1`, `type` e exatamente os campos definidos para esse tipo. Os restantes campos são strings. Chaves duplicadas, tipos errados, versões desconhecidas, tipos de mensagem inesperados e campos adicionais originam rejeição. O Base64 é o padrão canónico sem espaços nem quebras de linha.

| Tipo | Campos | Finalidade |
| --- | --- | --- |
| `REGISTER_REQUEST` | `agent_id`, `csr` | Pedido do Agent à CA. O CSR PKCS#10 é DER em Base64. |
| `REGISTER_RESPONSE` | `agent_id`, `certificate`, `root` | Certificado do Agent e raiz, em DER e Base64. O Agent compara a raiz com a já provisionada. |
| `CERTIFICATE_EXCHANGE` | `session`, `certificate` | Certificado do emissor, em DER e Base64. Agent1 fornece o identificador de sessão e Agent2 devolve o mesmo valor. |
| `SESSION_KEY` | `session`, `ciphertext` | Envelope RSA de 256 bytes em Base64. O conteúdo protegido são os 32 caracteres hexadecimais da chave. |
| `ENCRYPTED_MESSAGE` | `session`, `ciphertext` | Dados de aplicação. AES-128-ECB sobre bytes UTF-8 com padding PKCS#7, codificado em Base64. |
| `ERROR` | `code` | Resposta genérica de registo com `request_rejected`. |
| `DISCONNECT` | `session` | Pedido de encerramento e confirmação no sentido inverso com o mesmo identificador. |

Os certificados e CSR têm um limite binário de 4096 bytes por campo. O conteúdo de aplicação tem um máximo de **32 768 bytes UTF-8**, incluindo a possibilidade de uma mensagem vazia. O limite do texto cifrado é esse máximo mais um bloco de 16 bytes. O identificador de sessão tem 32 dígitos hexadecimais minúsculos. Serve para correlacionar mensagens e verificar o estado do diálogo.

## Sequências de estados

- **Registo.** Abrir ligação → `REGISTER_REQUEST` → `REGISTER_RESPONSE` ou `ERROR` → fechar ligação. O Agent guarda o certificado apenas depois de validar a resposta, a raiz, o CN e a chave.
- **Início da sessão direta.** Agent1 → `CERTIFICATE_EXCHANGE` → Agent2 → `CERTIFICATE_EXCHANGE` → Agent1 → `SESSION_KEY` → Agent2. Cada Agent valida o certificado do par antes de usar a chave de sessão.
- **Dados de aplicação.** Agent2 envia `ENCRYPTED_MESSAGE`, Agent1 recebe e pode responder com outro `ENCRYPTED_MESSAGE`. O padrão repete-se, com alternância de turnos. Cada receção exige o identificador da sessão em curso. O conteúdo é apresentado no terminal só após decifragem, remoção do padding e descodificação UTF-8.
- **Encerramento.** Quem tem o turno de enviar pode enviar `DISCONNECT`. O par confirma com `DISCONNECT` e os dois lados fecham a ligação. Um erro de estado, formato, transporte ou estabelecimento da sessão encerra a ligação direta. O par recebe apenas o efeito do fecho, sem diagnóstico detalhado de RSA.

A camada TCP não interpreta os algoritmos de sessão. As mensagens de controlo definem o fluxo. A cifragem de aplicação está em `v1/messaging.py`. Consultar as [limitações da V1](security_observations.md).
