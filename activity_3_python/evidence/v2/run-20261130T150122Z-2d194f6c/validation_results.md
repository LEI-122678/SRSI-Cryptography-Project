# Resultados

| ID | Objetivo | Esperado | Observado | Estado | Evidência |
| --- | --- | --- | --- | --- | --- |
| D01 | Processos e TCP loopback | 3 PID distintos, saída 0 e 2 listeners encerrados | PID distintos: 3. Saídas: {'Controller': 0, 'Agent2': 0, 'Agent1': 0}. Listeners encerrados: True. | PASS | Controller.jsonl, Agent1.jsonl, Agent2.jsonl |
| D02 | Emissão e validação dos certificados | 2 séries distintas e validação dos dois pares | Emitidos: 2. Séries distintas: 2. Validações dos pares: 2. | PASS | Controller.jsonl, Agent1.jsonl, Agent2.jsonl |
| D03 | Transporte RSA da chave de sessão | Envelope de 256 bytes aceite na mesma sessão | Envelopes enviados: 1. Recuperados: 1. Sessão comum: True. | PASS | Agent1.jsonl, Agent2.jsonl |
| D04 | Mensagem 1, Agent2 para Agent1 | 37 bytes UTF-8 recuperados integralmente | Correspondência do conteúdo e do texto cifrado: True. | PASS | Agent2.jsonl, Agent1.jsonl |
| D05 | Mensagem 2, Agent1 para Agent2 | 29 bytes UTF-8 recuperados integralmente | Correspondência do conteúdo e do texto cifrado: True. | PASS | Agent1.jsonl, Agent2.jsonl |
| D06 | Mensagem 3, Agent2 para Agent1 | 0 bytes UTF-8 recuperados integralmente | Correspondência do conteúdo e do texto cifrado: True. | PASS | Agent2.jsonl, Agent1.jsonl |
| D07 | Mensagem 4, Agent1 para Agent2 | 52 bytes UTF-8 recuperados integralmente | Correspondência do conteúdo e do texto cifrado: True. | PASS | Agent1.jsonl, Agent2.jsonl |
| D08 | Mensagem 5, Agent2 para Agent1 | 16 bytes UTF-8 recuperados integralmente | Correspondência do conteúdo e do texto cifrado: True. | PASS | Agent2.jsonl, Agent1.jsonl |
| D09 | Mensagem 6, Agent1 para Agent2 | 1008 bytes UTF-8 recuperados integralmente | Correspondência do conteúdo e do texto cifrado: True. | PASS | Agent1.jsonl, Agent2.jsonl |
| D10 | Encerramento da sessão | CLOSE/CLOSE_ACK autenticados | Encerramento confirmado: True. | PASS | Agent1.jsonl, Agent2.jsonl |
| D11 | Registo autorizado por SPKI | Agent1 e Agent2 validados | Autorizações do Controller: 2. | PASS | Controller.jsonl |
| D12 | Autenticação mútua e confirmação HMAC | Ambos confirmam antes da primeira mensagem de aplicação | Ordem e sessão confirmadas: True. | PASS | Agent1.jsonl, Agent2.jsonl |
| D13 | Contadores independentes | Aplicação em ordem 0, 1, 2 por direção | Contadores observados em ordem: True. | PASS | Agent1.jsonl, Agent2.jsonl |
