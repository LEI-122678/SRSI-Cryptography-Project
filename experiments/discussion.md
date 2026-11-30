# Discussão experimental

As conclusões referem-se à execução principal com Python 3.14.3, `cryptography` 50.0.2, pytest 9.2.0 e backend OpenSSL 4.0.3, em Windows 11, num Intel Core i7-12700H com aproximadamente 15,7 GiB de RAM visível. A comunicação usou apenas TCP IPv4 de loopback. [Ambiente registado](results/raw/run-20261130T151517Z-1502bb63/environment.json)

## Segurança e funcionalidade

- **E01.** Ambas as versões recuperaram 42 de 42 mensagens, 100%, em três sessões de eco com 14 receções cada. A amostra incluiu tamanho máximo, texto vazio, caracteres portugueses, CRLF e texto repetido. As quatro demonstrações adicionais em processos independentes também terminaram normalmente.
- **E02.** Em cada comparação, sete dos oito blocos da V1 duplicaram o primeiro e o texto cifrado completo foi igual em dois registos do mesmo texto. Na V2, observou-se zero duplicações entre os oito blocos de dados e o mesmo texto deu resultados cifrados diferentes. Para 128 B de texto, mediram-se 297 B por frame V1 e 351 B por frame V2, incluindo prefixo. A ausência de repetições nesta amostra só caracteriza o ensaio.
- **E03.** De 96 vetores alterados por versão, a V1 devolveu 95 erros de padding e um erro de UTF-8. A V2 rejeitou 96 na etapa de autenticação. Nenhum vetor foi entregue à aplicação em nenhuma versão neste ensaio. O resultado da V1 depende do padrão específico de alteração e dos dados. O erro de padding ou UTF-8 não é um controlo de integridade criptográfica. Um cabeçalho com sessão errada foi rejeitado em ambas. O ensaio do receptor não mediu a reação TCP à adulteração.
- **E04.** O receptor local V1 processou duas vezes o registo da fixture. O receptor V2 rejeitou a segunda entrega nas três repetições e conservou o contador em 1. A reação da ligação a uma repetição em trânsito ficou fora do ensaio.
- **E05.** A validação de um certificado público legítimo foi bem-sucedida em ambos os papéis e versões. Na V2, cada verificador PSS aceitou a prova correta e rejeitou a ausência de assinatura. Na V1, Agent1 gera o segredo e Agent2 demonstra capacidade de recuperá-lo no fluxo legítimo. A validação X.509 por si só não distingue a posse na sessão. Não foi medida uma sessão completa com identidade simulada sem chave privada.
- **E06 e E07.** Ambas aceitaram registo legítimo, recusaram identificador fora da lista e recusaram a substituição após associação. Na primeira associação com uma chave de teste diferente da autorizada, V1 aceitou e V2 recusou. A V2 depende da integridade do provisionamento administrativo. Ambas aceitaram o certificado legítimo e rejeitaram CA desconhecida, expiração, assinatura adulterada e identidade inesperada.
- **E08 a E10.** Ambas criaram material novo e recusaram um cabeçalho de sessão divergente. Na V1 esse controlo de contexto é declarativo. A V2 recusou também direção e sequência divergentes. A separação das chaves por direção foi verificada na regressão V2. O codec V1 aceitou o controlo legítimo de fecho sem autenticação e recusou um formato inválido. O receptor V2 autenticou o fecho legítimo e rejeitou o alterado. Os codecs recusaram a outra versão e a assinatura V2 falhou perante contexto de negociação alterado. As integrações defensivas da regressão confirmaram o fecho da ligação perante uma versão incompatível. Um fecho TCP físico continua possível em qualquer versão.
- **E11.** Com as chaves descartáveis das próprias fixtures, a recuperação posterior pelo titular reproduziu o segredo nas três repetições de ambas as versões. O resultado é compatível com a dependência de uma chave RSA de longo prazo. Com ECDHE autenticado e eliminação efetiva das chaves efémeras, uma chave de autenticação comprometida depois da sessão não daria, por si só, o segredo do acordo gravado.

[Matriz de segurança](results/tables/run-20261130T151517Z-1502bb63/security_matrix.md) · [Observações](results/raw/run-20261130T151517Z-1502bb63/security.csv)

## Desempenho

| Mediana | V1 | V2 |
| --- | ---: | ---: |
| Registo TCP com emissão nova | 10,662 ms | 9,536 ms |
| Negociação TCP | 2,076 ms | 3,777 ms |
| Negociação TCP, P95 | 3,498 ms | 5,641 ms |
| RTT para 16 B | 0,138 ms | 0,130 ms |
| RTT para 32 768 B | 0,958 ms | 0,879 ms |
| Débito útil para 32 768 B | 65,24 MiB/s | 71,13 MiB/s |
| Bytes no fio, ida e volta de 16 B por mensagem | 298 B | 408 B |
| Bytes no fio, ida e volta de 32 768 B por mensagem | 87 634 B | 87 744 B |

A negociação V2 teve mais **1,702 ms** na mediana, **+82,0%**. A diferença agrega validações, PSS, OAEP, HMAC, HKDF, tráfego e escalonamento. As medições isoladas na V2 foram 0,508 ms para assinar PSS, 0,038 ms para verificar, 0,037 ms para cifrar OAEP, 0,509 ms para abrir o envelope e **0,031 ms** para o conjunto HKDF de seis derivações. Estes valores isolados não decompõem o RTT da negociação, em que as operações ocorrem nos dois papéis.

A proteção de registos teve medianas próximas. Aos 16 B, a cifragem mediu 0,0055 ms na V1 e 0,0054 ms na V2. Aos 32 768 B, mediu 0,1027 e 0,1020 ms. Nas duas versões a descodificação, a cifragem e o tratamento do registo coexistem na mesma medição. O RTT V2 foi inferior em seis dos sete tamanhos e ligeiramente superior aos 64 B. É uma observação de uma campanha e pode depender do escalonamento ou da implementação. A hipótese de aceleração por hardware não foi isolada.

O overhead adicional observado foi de **110 B por ida e volta** em todos os tamanhos, com JSON, Base64 e prefixos incluídos. Representou **36,9%** sobre o tráfego V1 aos 16 B e **0,13%** aos 32 768 B. A maior diferença proporcional neste cenário concentra-se nas mensagens pequenas. O registo foi ligeiramente mais rápido na V2 nesta campanha, apesar da verificação adicional. O custo do SQLite e a variabilidade impedem atribuir essa diferença ao mecanismo de autorização. O tempo total mediano das duas demonstrações por versão foi de 1,049 s e 1,089 s, com arranque e provisionamento incluídos.

[Estatísticas completas](results/processed/run-20261130T151517Z-1502bb63/statistics.csv) · [Diferenças](results/tables/run-20261130T151517Z-1502bb63/performance_delta.csv)

## Limitações da comparação

Uma máquina, um backend e uma única campanha não mostram variabilidade entre hosts ou dias. As repetições TCP partilham sessões por configuração. Os casos de segurança no receptor não representam uma campanha de intrusão. Os gráficos são descritivos. Os resultados não estabelecem significância estatística, segurança absoluta ou prontidão para produção. A V2 continua dependente da raiz, do provisionamento, do armazenamento local e das chaves RSA estáticas.

As medidas de bytes são de frames de aplicação com JSON, Base64 e prefixos. Os custos TCP/IP ficaram fora da medição. A taxa calculada representa débito útil do diálogo sequencial. Os números históricos mantêm o desenho e a unidade experimental da execução original.

Os [resultados complementares](supplement.md) têm um identificador separado. E03B variou tamanho e posição. E04B verificou registos novos com texto igual e fecho TCP. E05B verificou a rejeição no arranque perante falhas nas credenciais locais em cada papel.
