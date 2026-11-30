# Experiências complementares de segurança

Execução `run-20261130T155954Z-2e6a6405`, em Windows, com Python 3.14.3 e `cryptography` 50.0.2. Todas as chaves e os textos foram gerados para o laboratório. Os ficheiros originais E03, E04, E05 e as 33 874 medições mantêm-se como conjuntos distintos.

| Ensaio | Desenho | V1 observada | V2 observada | Limite |
| --- | --- | --- | --- | --- |
| [E03B](results/supplements/run-20261130T155954Z-2e6a6405/E03B.csv) | 4 tamanhos: 32, 128, 1024 e 32 768 B. Alteração no início, meio ou fim. 12 por célula e versão | 96 erros UTF-8 no início/meio e 48 erros de padding no fim. Zero entregas | 144 rejeições de autenticação, zero entregas e contador 0 após cada entrada alterada | Aceitação em outros padrões não avaliada |
| [E04B](results/supplements/run-20261130T155954Z-2e6a6405/E04B.csv) | Três sessões TCP por versão, seis registos novos por sessão com texto idêntico | 18 entregas, fecho normal, três portas reabertas | 18 entregas, fecho autenticado, três portas reabertas. Cada Agent termina com contadores de receção/envio 4/4 | Reenvio de um frame antigo não executado em TCP |
| [E05B](results/supplements/run-20261130T155954Z-2e6a6405/E05B.csv) | Um processo por papel, versão e condição. 8 arranques | Quatro saídas 1 antes de negociar: chave bloqueada ou discrepância certificado/chave | Quatro saídas 1 antes de negociar pelas mesmas condições | Sem sessão de impersonação ou comprovação remota neste ensaio |

E03B incluiu um controlo legítimo bem-sucedido após cada tentativa no receptor da fixture. A concentração de erros UTF-8 na V1 difere dos 95 erros de padding e um erro de UTF-8 do ensaio inicial E03. Uma alteração anterior ao último bloco pode deixar o padding intacto e ainda inviabilizar a descodificação. A V1 não autentica os registos. A V2 bloqueou a entrega em todos os vetores testados.

Em E04B, texto repetido representa a mesma mensagem de aplicação cifrada novamente. A V2 avança os contadores e usa um nonce novo por registo. A rejeição de repetição continua documentada no E04 e nos testes locais do receptor V2. Na rede, este complemento mede entrega legítima, contadores e libertação de recursos.

Em E05B, a falha de desbloqueio precedeu a verificação da correspondência. Na condição de discrepância, o certificado era um objeto de teste válido da CA local e a chave carregada tinha outro par público. Em Agent1 e Agent2, a montagem local recusou iniciar a negociação, e por isso a validação remota, a prova de posse, a recuperação do segredo e a confirmação da sessão ficaram sem observação nesse cenário. As demonstrações integrais exercitam o caminho legítimo. Os testes V2 de integração anteriores exercitam a rejeição de confirmação errada numa negociação. O comportamento de um par que apresenta remotamente um certificado sem a chave privada não foi medido.
