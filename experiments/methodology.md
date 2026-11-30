# Metodologia da campanha V1–V2

## Questões e hipóteses

- **Funcionalidade.** Ambas as versões devem recuperar integralmente, nos dois sentidos, conteúdo legítimo com tamanhos e codificações distintos (E01).
- **Proteção do canal.** A V1 permite observação de padrões ECB e carece de autenticação de registos e contadores. A V2 deve rejeitar alterações, sequências repetidas, papéis e contextos incompatíveis (E02–E05 e E08–E10).
- **PKI e autorização.** A verificação X.509 é comum. A primeira associação da V1 depende da assinatura do CSR e do identificador permitido. A V2 deve exigir também o SPKI provisionado. RSA estático mantém a limitação de sigilo futuro nas duas versões (E06, E07 e E11).
- **Desempenho.** A negociação V2 tem operações e mensagens adicionais. O custo relativo de proteção de registos e o overhead podem depender do tamanho. Os resultados serão descritivos, sem hipótese de superioridade universal.

## Desenho e critérios

A variável independente principal é a versão. Controlam-se máquina, interpretador, biblioteca, loopback IPv4, RSA 2048, textos, tamanhos, critérios de equivalência e interface medida. Variáveis dependentes incluem bytes recuperados, aceitação, rejeição, contador, bytes no fio, duração e débito útil. A regressão é executada à parte, sem a contabilizar como amostras experimentais.

Os ensaios de propriedades usam três repetições independentes por cenário e versão, com dados fictícios, chaves novas e registos criados na memória. E01 usa um diálogo TCP de 14 mensagens por sessão, sete em cada sentido. As propriedades de autenticação, adulteração, replay e compatibilidade são exercitadas no limite do codec, do verificador ou do receptor local, com as integrações defensivas existentes como evidência complementar. A apresentação de um certificado é avaliada separadamente da prova criptográfica. Os ensaios de controlo locais não medem impersonação completa, injeção em ligações ou encerramento remoto após uma alteração. Em E11 testa-se a recuperação normal, mais tarde, de um envelope criado na própria execução com a respetiva chave descartável. A análise de sigilo futuro extrapola desse mecanismo, sem captura externa.

Considera-se correta uma recuperação se os bytes UTF-8 coincidirem. Uma rejeição deve ser observável no verificador, na aplicação ou no controlo de estado, conforme o cenário. Um erro ocasional de padding ou formato não demonstra integridade. Uma eventual aceitação inesperada fica no CSV e é discutida. Nenhum resultado é descartado como outlier. Falhas operacionais interrompem a campanha e o identificador da tentativa mantém a evidência já escrita.

## Desempenho e estatística

- Tamanhos em bytes UTF-8: 16, 64, 256, 1024, 4096, 16384 e 32768. Os dados de medição são ASCII para fixar o número de bytes, e 32768 é o máximo de aplicação das duas versões.
- **Microbenchmarks:** 1000 chamadas medidas de cifragem e decifragem por tamanho e versão, com 20 de aquecimento. Medem a API de proteção e recuperação do registo. A V2 inclui preparação e verificação do contexto, Base64 na API de registo e contadores. O escopo é a implementação, sem atribuir a diferença ao núcleo AES isoladamente. Em cada cifragem GCM muda o contador.
- **Registo e negociação:** 30 repetições medidas por versão e três de aquecimento. O registo TCP mede pedido pronto até resposta recebida, com emissão nova por amostra e autorização preparada fora do relógio. A negociação mede desde o início no cliente, com TCP ligado, até o cliente e o servidor completarem as suas operações. Inclui validação X.509, transportes, PSS e confirmação quando aplicáveis. Tempos de chamadas HKDF e PSS/OAEP são medidos separadamente em microbenchmarks de componentes, com 30 amostras por operação e três de aquecimento.
- **Aplicação TCP:** 100 idas e voltas por tamanho e versão e dez de aquecimento, sobre uma sessão já estabelecida. Um pedido e uma resposta do mesmo tamanho são cifrados, enviados e recuperados. Mede-se RTT, débito útil de ida e volta e bytes serializados incluindo prefixo de quatro bytes. O débito em MiB/s é o total de texto útil nos dois sentidos dividido pelo RTT de cada amostra. Este é débito de diálogo sequencial e não capacidade de saturação.
- **Processos:** duas demonstrações completas por versão, em processos independentes. O tempo de parede inclui arranque, provisionamento, registo, comunicação e verificação. Não se mistura com as métricas anteriores.
- Usa-se `perf_counter_ns()`. A ordem de V1 e V2 alterna por amostra no registo/negociação e por tamanho nos ensaios micro/TCP. Estatística por configuração: N, média, mediana, desvio-padrão amostral, mínimo, máximo, P95 e IQR. Os quantis usam interpolação linear em `(n−1)p`. As diferenças são V2−V1, com percentagem relativa à mediana da V1. Tempos agregados em ms, bytes em B e débito em MiB/s, com unidades por linha.

As medições correm numa máquina Windows e o escalonamento e o estado do sistema não são fixados. A PKI de laboratório, o loopback e o âmbito dos temporizadores limitam a generalização. Não se estima significância, impacto em produção ou efeitos de hardware isolados.

## Unidade experimental e renovação de material

- Em `security.py`, a PKI de referência (CA, pares RSA dos Agents e certificados) foi gerada uma vez e reutilizada nos cenários que comparam a mesma cadeia. E06 gerou chaves novas de pedido por versão e repetição. E07 gerou certificados de teste a partir da PKI de referência e E11 gerou um destinatário RSA novo por observação. As sessões e fixtures de registo de aplicação usadas nos restantes cenários foram criadas localmente com segredos novos.
- No benchmark de registo e negociação, reutilizaram-se a mesma CA e chaves/certificados de Agent dentro da campanha para equilibrar as versões. Cada registo começou com armazenamento de emissão novo. Cada negociação abriu TCP novo e produziu chaves ou segredo de sessão novos. As quatro demonstrações integrais em processos independentes criaram as suas próprias CA e chaves RSA.
- Nos microbenchmarks de registo de aplicação e no diálogo TCP, cada combinação tamanho/versão usou um par de estados de sessão novo. Aquecimento e repetições de uma combinação partilharam essa sessão. Os 100 RTT são medições sucessivas correlacionáveis, com chaves, sockets e condições locais partilhados. A V2 usou um contador diferente por registo.
- Os bytes publicados são bytes dos **frames de aplicação** nos dois sentidos, incluindo JSON, Base64 e prefixo de comprimento. A medição exclui cabeçalhos TCP/IP e os restantes custos de rede, incluindo retransmissões e ACK. O débito útil descreve o diálogo sequencial pedido–resposta. A capacidade de saturação exigiria outro desenho e a significância estatística exigiria amostragem e inferência adequadas.

Consultar a [metodologia e matriz dos complementos](supplement.md), que usam identificador e resultados próprios.
