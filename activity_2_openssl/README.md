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
- `evidence/<id>/` guarda a versão, o registo dos comandos, as verificações e as matrizes de resultados públicas. A [validação](validation_results.md) aponta para as duas execuções concluídas.

Consultar o [guia de implementação](implementation_guide.md) para os comandos manuais e as [observações de segurança](security_observations.md) para as limitações do protocolo.

## Exportação para revisão externa

O material criptográfico e as frases-passe da demonstração são descartáveis e destinam-se a testes fictícios. Guardar as frases-passe junto do PEM cifrado facilita a reprodução do laboratório, mas dá acesso às duas partes a quem puder ler o diretório privado. A Atividade 3 gera chaves próprias.

O ZIP anterior na raiz inclui o diretório de execução e deve permanecer local. A partir da raiz do projeto, criar a exportação revista com a lista explícita de configuração, código, documentação e evidências públicas. O exportador recusa sobrescrever ficheiros de destino e verifica o inventário e os bytes do arquivo. Os links para outras atividades referem-se ao repositório completo.

```powershell
& .\.venv\Scripts\python.exe scripts/export_review.py openssl outputs/activity_2_openssl_review.zip
& .\.venv\Scripts\python.exe scripts/export_review.py openssl outputs/activity_2_openssl_review.zip --verify
```
