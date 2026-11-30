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

Os comandos abaixo partem de um clone do GitHub e usam PowerShell no Windows. A configuração da aplicação está no [README principal](../README.md#instalar-e-executar). A lista de dependências das figuras fixa Matplotlib 3.10.8.

```powershell
git clone https://github.com/LEI-122678/SRSI-Cryptography-Project.git
Set-Location SRSI-Cryptography-Project
python -m venv .venv
& ./.venv/Scripts/python.exe -m pip install -r requirements.txt -r experiments/requirements-figures.txt
powershell.exe -NoProfile -ExecutionPolicy Bypass -File experiments/scripts/run_campaign.ps1
```

A campanha cria um novo identificador de execução e usa a `.venv` também para os gráficos. O parâmetro opcional `-FigurePython` seleciona outro interpretador com Matplotlib instalado. Para executar partes individuais, chamar `experiments/scripts/campaign.py` com o interpretador da `.venv` e escolher `--only security`, `--only micro`, `--only tcp` ou `--only performance`. Os ensaios parciais criam novos diretórios e produzem CSV individuais.

`process_results.py <run>` e `figures.py <run>` esperam os dados de uma campanha completa. Para reconstruir as tabelas históricas, usar uma cópia com os dados brutos e sem as pastas de saída derivada do identificador em causa. `regression.py <run>` executa pytest separadamente das medições de desempenho. Para executar apenas os ensaios complementares, usar `& ./.venv/Scripts/python.exe experiments/scripts/supplement.py`. Os ficheiros brutos dos processos e as chaves ficam em `runtime/`.
