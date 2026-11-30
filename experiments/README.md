# Campanha experimental V1–V2

Execução principal de 30 de novembro de 2026, `run-20261130T151517Z-1502bb63`.

- [Metodologia](methodology.md) · [Discussão](discussion.md)
- [Complementos E03B, E04B e E05B](supplement.md)
- [Ambiente](results/raw/run-20261130T151517Z-1502bb63/environment.json) · [Comando e estado](results/raw/run-20261130T151517Z-1502bb63/command.json)
- [Observações E01–E11](results/raw/run-20261130T151517Z-1502bb63/security.csv) · [Matriz Markdown](results/tables/run-20261130T151517Z-1502bb63/security_matrix.md) · [Matriz CSV](results/tables/run-20261130T151517Z-1502bb63/security_matrix.csv)
- [Medições individuais](results/raw/run-20261130T151517Z-1502bb63/performance.csv) · [Estatísticas](results/processed/run-20261130T151517Z-1502bb63/statistics.csv) · [Diferenças absolutas e relativas](results/tables/run-20261130T151517Z-1502bb63/performance_delta.csv)
- [Regressão da aplicação](evidence/test-all-20261130T151651Z-96f3c61a/pytest.txt) · [Auditoria da campanha](evidence/run-20261130T151517Z-1502bb63/audit.txt)

## Figuras

Os PDFs são vetoriais e os PNG têm 300 dpi. Para LaTeX, usar os PDF com `graphicx`.

| Figura | PDF | PNG |
| --- | --- | --- |
| Negociação | [PDF](results/figures/run-20261130T151517Z-1502bb63/01-negociacao.pdf) | [PNG](results/figures/run-20261130T151517Z-1502bb63/01-negociacao.png) |
| Latência | [PDF](results/figures/run-20261130T151517Z-1502bb63/02-latencia.pdf) | [PNG](results/figures/run-20261130T151517Z-1502bb63/02-latencia.png) |
| Cifragem | [PDF](results/figures/run-20261130T151517Z-1502bb63/03-cifragem.pdf) | [PNG](results/figures/run-20261130T151517Z-1502bb63/03-cifragem.png) |
| Decifragem | [PDF](results/figures/run-20261130T151517Z-1502bb63/04-decifragem.pdf) | [PNG](results/figures/run-20261130T151517Z-1502bb63/04-decifragem.png) |
| Débito | [PDF](results/figures/run-20261130T151517Z-1502bb63/05-debito.pdf) | [PNG](results/figures/run-20261130T151517Z-1502bb63/05-debito.png) |
| Overhead | [PDF](results/figures/run-20261130T151517Z-1502bb63/06-overhead.pdf) | [PNG](results/figures/run-20261130T151517Z-1502bb63/06-overhead.png) |
| Distribuição | [PDF](results/figures/run-20261130T151517Z-1502bb63/07-distribuicao.pdf) | [PNG](results/figures/run-20261130T151517Z-1502bb63/07-distribuicao.png) |
| Propriedades observadas | [PDF](results/figures/run-20261130T151517Z-1502bb63/08-matriz.pdf) | [PNG](results/figures/run-20261130T151517Z-1502bb63/08-matriz.png) |

## Reproduzir

Executar na raiz, com a `.venv` da Atividade 3. Para reproduzir a partir dos ZIP, extrair a revisão da Atividade 3 e o ZIP de experiências com a mesma raiz. A produção das figuras usa Matplotlib 3.10.8. Nesta campanha foi usado um interpretador local que já o tinha instalado. Para instalar a dependência de desenho separadamente, usar `experiments/requirements-figures.txt` com o interpretador escolhido.

```powershell
& ./experiments/scripts/run_campaign.ps1 -FigurePython 'C:/caminho/para/python.exe'
```

Sem `-FigurePython`, o script usa a `.venv` também para os gráficos. Para executar partes individuais, usar `campaign.py --only security`, `--only micro`, `--only tcp` ou `--only performance`. Os ensaios parciais criam novos diretórios e produzem CSV individuais. `process_results.py <run>` e `figures.py <run>` esperam uma campanha completa. `regression.py <run>` executa pytest separado das amostras de desempenho. Os ficheiros brutos de processos e as chaves ficam em `runtime/`, ignorado pelo Git.
