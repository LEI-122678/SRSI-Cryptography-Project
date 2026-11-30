# Atividade 2 — Demonstração do protocolo com OpenSSL

Demonstração académica local das operações do [protocolo original](../activity_1_design/protocol_specification.md). Usa o Controller como autoridade certificadora e simula o registo e a comunicação entre Agent1 e Agent2 com ficheiros fictícios.

## Execução

Abrir Windows PowerShell de 64 bits na raiz do projeto. O OpenSSL tem de estar no PATH e a DLL `libcrypto` da mesma versão principal e arquitetura tem de estar junto do executável. O ambiente validado usa OpenSSL 4.0.3.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\activity_2_openssl\scripts\run_demo.ps1
```

A opção `-ExecutionPolicy Bypass` aplica-se apenas ao processo invocado. Se a política em vigor permitir a execução direta, usar `& .\activity_2_openssl\scripts\run_demo.ps1`. Cada execução cria um identificador novo e escreve o resultado na consola. Guardar esse identificador para associar os ficheiros de trabalho às evidências.

## Organização

- [`openssl.cnf`](openssl.cnf) contém os perfis e a política da CA.
- [`run_demo.ps1`](scripts/run_demo.ps1) coordena os módulos `Common.ps1`, `Pki.ps1`, `Session.ps1` e `Validation.ps1`. O adaptador `OpenSslAes.cs` serve de ligação à API EVP.
- `runtime/<id>/Controller/`, `Agent1/` e `Agent2/` guardam o material local de cada entidade. `exchange/` simula o transporte. `validation/` mantém os dados de teste. Todo o diretório `runtime/` é ignorado pelo Git.
- `evidence/<id>/` guarda a versão, os comandos, as verificações e as matrizes públicas.

Os comandos manuais, da geração das chaves à cifragem das mensagens, constam do [guia de implementação](implementation_guide.md).

## Resultados e limites

Duas execuções com OpenSSL 4.0.3 em Windows PowerShell 5.1 e PowerShell 7 terminaram com **22/22 verificações cada**. Confirmou-se material RSA e de sessão distinto entre execuções. [Execução 5.1](evidence/run-20261130T140923Z-d8870ec3/validation_results.md) · [Execução 7](evidence/run-20261130T140951Z-8efa8338/validation_results.md) · [Reprodutibilidade](evidence/reproducibility.txt)

- **PKI.** Validaram-se a raiz, os dois CSR, a cadeia, a validade e o CN esperado dos Agents. A raiz teve série `1000` em hexadecimal e os Agents tiveram as séries `01` e `02`. A validação do certificado pressupõe uma raiz autêntica e é distinta da prova de posse em sessão. [Validações PKI](evidence/run-20261130T140923Z-d8870ec3/pki_checks.txt) · [Certificados](evidence/run-20261130T140923Z-d8870ec3/certificates.txt)
- **Sessão e mensagens.** A representação de 32 caracteres hexadecimais da chave viajou num envelope RSA de 256 bytes. As cópias da chave coincidiram. Recuperaram-se seis mensagens de 34, 29, 2, 50, 16 e 451 bytes, com texto português e quebras de linha na de 50 bytes. [Sessão](evidence/run-20261130T140923Z-d8870ec3/session.txt) · [Mensagens](evidence/run-20261130T140923Z-d8870ec3/messages.txt)
- **Ensaios negativos.** A palavra-passe incorreta e o CSR adulterado devolveram código 1. O certificado de outra CA e o certificado adulterado foram rejeitados com código 2. A chave RSA incorreta produziu bytes distintos da chave esperada apesar do código 0, comportamento compatível com a rejeição implícita de PKCS#1 v1.5. O critério registado foi a não recuperação do segredo. [Ensaios negativos](evidence/run-20261130T140923Z-d8870ec3/negative_tests.txt) · [OpenSSL EVP](https://docs.openssl.org/4.0/man3/EVP_PKEY_decrypt/#warnings)
- **ECB.** Três blocos iguais de 16 bytes produziram três blocos cifrados iguais. O bloco de padding foi distinto. ECB revela repetições e carece de autenticação dos registos e de proteção contra repetição. O transporte RSA carece de confirmação autenticada e de sigilo futuro. [Evidência ECB](evidence/run-20261130T140923Z-d8870ec3/ecb_pattern.txt) · [Análise do protocolo original](../activity_1_design/protocol_specification.md#análise-de-segurança)

O laboratório usa uma conta Windows e separa os papéis por diretórios. Quem tiver acesso ao diretório privado pode ler tanto o PEM cifrado como a frase-passe descartável. O material fica em `runtime/`.
