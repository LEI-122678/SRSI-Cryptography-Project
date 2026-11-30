# Resultados da execução

| ID | Objetivo | Esperado | Observado | Estado | Evidência |
| --- | --- | --- | --- | --- | --- |
| P01 | Chave privada do Controller protegida | PKCS#8 cifrado e desbloqueio aceite | PEM cifrado e PBES2/PBKDF2/AES-256-CBC: True; pkey -check exit=0 | PASS | certificates.txt; commands.txt |
| P02 | Raiz autoassinada e correspondente à chave | Assinatura válida, perfil CA e mesma chave pública | verify -check_ss_sig exit=0; perfil e validade: True; correspondência: True | PASS | pki_checks.txt; certificates.txt |
| P03-1 | Assinatura e registo do CSR de Agent1 | Assinatura válida e CN autorizado | req -verify exit=0; subject=CN=Agent1; autorizado: True | PASS | pki_checks.txt |
| P04-1 | Emissão do certificado de Agent1 | Perfil de Agent, chave local cifrada e cópia da raiz | ca exit=0; perfil: True; chave cifrada: True; correspondência: True; raiz idêntica: True | PASS | certificates.txt; commands.txt |
| P03-2 | Assinatura e registo do CSR de Agent2 | Assinatura válida e CN autorizado | req -verify exit=0; subject=CN=Agent2; autorizado: True | PASS | pki_checks.txt |
| P04-2 | Emissão do certificado de Agent2 | Perfil de Agent, chave local cifrada e cópia da raiz | ca exit=0; perfil: True; chave cifrada: True; correspondência: True; raiz idêntica: True | PASS | certificates.txt; commands.txt |
| P05 | Separação de identidades e chaves | Chaves públicas e números de série distintos | Agent1 serial=01; Agent2 serial=02; chaves e séries distintas: True | PASS | certificates.txt |
| P06-1 | Agent1 valida o certificado recebido de Agent2 | Cadeia, validade temporal e CN esperado | verify exit=0; subject=CN=Agent2 | PASS | pki_checks.txt |
| P06-2 | Agent2 valida o certificado recebido de Agent1 | Cadeia, validade temporal e CN esperado | verify exit=0; subject=CN=Agent1 | PASS | pki_checks.txt |
| P07 | Transporte RSA da chave de sessão | Envelope de 256 bytes e igualdade exata das chaves | RSA encrypt exit=0; decrypt exit=0; envelope 256 bytes; igualdade: True | PASS | session.txt |
| A | Agent2 envia texto UTF-8 a Agent1 | Base64 reversível e recuperação byte a byte | UTF-8 34 bytes; cifrado 48 bytes; igualdade binária: True | PASS | messages.txt |
| B | Agent1 envia texto UTF-8 a Agent2 | Base64 reversível e recuperação byte a byte | UTF-8 29 bytes; cifrado 32 bytes; igualdade binária: True | PASS | messages.txt |
| C1 | Agent2 envia texto UTF-8 a Agent1 | Base64 reversível e recuperação byte a byte | UTF-8 2 bytes; cifrado 16 bytes; igualdade binária: True | PASS | messages.txt |
| C2 | Agent1 envia texto UTF-8 a Agent2 | Base64 reversível e recuperação byte a byte | UTF-8 50 bytes; cifrado 64 bytes; igualdade binária: True | PASS | messages.txt |
| C3 | Agent2 envia texto UTF-8 a Agent1 | Base64 reversível e recuperação byte a byte | UTF-8 16 bytes; cifrado 32 bytes; igualdade binária: True | PASS | messages.txt |
| C4 | Agent1 envia texto UTF-8 a Agent2 | Base64 reversível e recuperação byte a byte | UTF-8 451 bytes; cifrado 464 bytes; igualdade binária: True | PASS | messages.txt |
| N01 | Password incorreta | OpenSSL rejeita a abertura da chave | pkey exit=1; chave não desbloqueada | PASS | negative_tests.txt; commands.txt |
| N02 | Certificado emitido por outra CA | Válido com a sua CA e rejeitado pelo Controller | Com a própria raiz exit=0; com a raiz do Controller exit=2 | PASS | negative_tests.txt |
| N03 | Certificado com assinatura adulterada | Interpretação possível e assinatura rejeitada | Leitura exit=0; verificação da assinatura exit=2 | PASS | negative_tests.txt |
| N04 | CSR com assinatura adulterada | Interpretação possível e assinatura rejeitada | Leitura exit=0; verificação da assinatura exit=1 | PASS | negative_tests.txt |
| N05 | Recuperação RSA com chave privada incorreta | Sem recuperação do segredo original | pkeyutl exit=0; saída não vazia: True; coincide com o segredo: False | PASS | negative_tests.txt |
| ECB01 | Padrões visíveis em AES-ECB | Três blocos iguais de 16 bytes geram três blocos cifrados iguais | 48 bytes de entrada; 64 cifrados; três primeiros blocos iguais: True; bloco de padding distinto: True | PASS | ecb_pattern.txt |
