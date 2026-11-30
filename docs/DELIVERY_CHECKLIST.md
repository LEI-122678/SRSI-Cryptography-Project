# Lista de verificação da entrega

- [x] Atividades 1, 2 e 3 rastreadas às páginas e figuras do documento de apoio. [Matriz](REQUIREMENTS_TRACEABILITY.md)
- [x] V2 por omissão, V1 explicitamente disponível e regressão em instalação limpa. [Validação](FINAL_VALIDATION.md)
- [x] Histórico mantido e complementos publicados sob novo identificador. [Campanha](../experiments/README.md) · [Complementos](../experiments/supplement.md)
- [x] Relatório académico preparado através de notas, referências, métricas e caminhos dos gráficos. [Material para o relatório](REPORT_MATERIAL.md)
- [x] Lista de ficheiros sujeitos a revisão para um eventual primeiro commit. [Inventário](COMMIT_CANDIDATES.txt)

O ZIP integral reúne as três atividades, os resultados públicos das experiências, as dependências, a documentação e as ferramentas de exportação. Os dois ZIP temáticos destinam-se à revisão da implementação Python e das experiências. O PDF de Carlos Serrão e os diretórios de execução local ficam fora da distribuição, assim como chaves privadas, palavras-passe, segredos, ambientes virtuais, metadados Git e ZIP aninhados. Os gráficos e diagramas de autoria do projeto são incluídos.

- `activity_1_design/` inclui os requisitos, os diagramas editáveis e as versões para leitura.
- `activity_2_openssl/` inclui configuração, guias, scripts, auxiliar C# e evidências históricas.
- `activity_3_python/` inclui código, testes, documentação de ambas as versões e evidências históricas.
- `experiments/` inclui os resultados brutos, tabelas, figuras, evidências, complementos e scripts. As dependências de desenho estão em `experiments/requirements-figures.txt`.
- `docs/` inclui a documentação de entrega, o plano, o progresso e as evidências da validação limpa. `scripts/` contém os exportadores e a raiz inclui as dependências da aplicação.

Inventários verificados na preparação da entrega. ZIP Python, 150 ficheiros. ZIP de experiências, 59 ficheiros. ZIP integral, 279 ficheiros e 251 ligações relativas Markdown resolvidas. Os ZIP temáticos devem ser extraídos na mesma raiz quando usados em conjunto. O ZIP integral contém também os destinos da documentação transversal.

Para repetir a validação, extrair o ZIP integral e seguir as instruções do README que o acompanha. Na Fase 7, a verificação do ZIP local usou `python scripts/export_final.py outputs/SRSI-Cryptography-Project-final-review.zip --verify` sobre o estado do projeto nessa fase. A exportação deriva o inventário elegível do Git e verifica o inventário, o CRC e a igualdade dos bytes. [Código de exportação](../scripts/export_final.py)

A revisão da Fase 7 foi concluída em ambiente local. A publicação posterior e as verificações do repositório constam do [registo de progresso](PROGRESS.md).
