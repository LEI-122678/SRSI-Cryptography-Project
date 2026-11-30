# Resultados da validação

As duas execuções completas de 30 de novembro de 2026 terminaram com **22 PASS e 0 FAIL cada** em OpenSSL 4.0.3. A comparação confirmou chaves RSA novas para as três entidades e uma chave de sessão diferente entre as execuções.

- **Windows PowerShell 5.1.26100.10068**, execução `run-20261130T140923Z-d8870ec3`. [Tabela Markdown](evidence/run-20261130T140923Z-d8870ec3/validation_results.md) · [CSV](evidence/run-20261130T140923Z-d8870ec3/validation_results.csv) · [Comandos e códigos de saída](evidence/run-20261130T140923Z-d8870ec3/commands.txt)
- **PowerShell 7.6.9**, execução `run-20261130T140951Z-8efa8338`. [Tabela Markdown](evidence/run-20261130T140951Z-8efa8338/validation_results.md) · [CSV](evidence/run-20261130T140951Z-8efa8338/validation_results.csv) · [Ambiente](evidence/run-20261130T140951Z-8efa8338/environment.txt)
- [Auditoria de reprodutibilidade e do Git](evidence/reproducibility.txt)

## Resultados observados

- **PKI.** A raiz autoassinada e os dois certificados foram validados. A raiz obteve a série hexadecimal `1000`. Agent1 e Agent2 tiveram, respetivamente, séries `01` e `02` na mesma CA. Os Agents validaram a cadeia com as suas cópias da raiz e confirmaram o CN esperado. As assinaturas dos dois CSR foram aceites. [Certificados e impressões digitais SHA-256](evidence/run-20261130T140923Z-d8870ec3/certificates.txt) · [Validações PKI](evidence/run-20261130T140923Z-d8870ec3/pki_checks.txt)
- **Chave de sessão.** A representação de 32 caracteres hexadecimais foi transportada num envelope RSA de 256 bytes. A cifragem e a decifragem terminaram com código 0 e as cópias da chave coincidiram byte a byte. [Evidência da sessão](evidence/run-20261130T140923Z-d8870ec3/session.txt)
- **Mensagens.** A levou 34 bytes de Agent2 para Agent1 e B levou 29 bytes no sentido inverso. C incluiu quatro mensagens de 2, 50, 16 e 451 bytes. A mensagem de 50 bytes inclui caracteres portugueses, espaços e quebras de linha. Os seis ficheiros recuperados coincidiram byte a byte com os originais. [Tamanhos e SHA-256 das mensagens fictícias](evidence/run-20261130T140923Z-d8870ec3/messages.txt)
- **Ensaios negativos.** A password incorreta deu código 1. O certificado de outra CA foi aceite pela sua raiz e rejeitado pela raiz do Controller (código 2). A assinatura adulterada do certificado deu código 2 e a do CSR deu código 1. A chave privada RSA incorreta produziu saída e código 0 nas duas execuções, mas a saída diferiu da chave original. A tabela regista este resultado como PASS do teste de não recuperação. [Saídas dos ensaios negativos](evidence/run-20261130T140923Z-d8870ec3/negative_tests.txt)
- **Padrões ECB.** Três blocos de texto iguais de 16 bytes produziram três blocos cifrados iguais. O quarto bloco, correspondente ao padding de um bloco completo, foi distinto. [Evidência ECB](evidence/run-20261130T140923Z-d8870ec3/ecb_pattern.txt)

Para reproduzir, seguir o [guia](implementation_guide.md). O diretório `runtime/<id>/` guarda localmente as entradas, o transporte e os ficheiros recuperados de cada execução.
