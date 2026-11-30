"""Render the measured results as PNG and vector PDF."""
import argparse
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle

from process_results import ROOT, read

COLORS = {"V1": "#254f78", "V2": "#ad562c"}
MARKERS = {"V1": "o", "V2": "s"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    parser.add_argument("--destination", type=Path)
    args = parser.parse_args()
    data = read(ROOT / "results/processed" / args.run / "statistics.csv")
    target = args.destination or ROOT / "results/figures" / args.run
    target.mkdir(parents=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "pdf.fonttype": 42, "figure.dpi": 100})

    def finish(fig, name, source):
        fig.text(0.015, 0.012, f"{source} · {args.run}", fontsize=8, color="#444444")
        fig.tight_layout(rect=(0, 0.055, 1, 1))
        fig.savefig(target / f"{name}.png", dpi=300)
        fig.savefig(target / f"{name}.pdf")
        plt.close(fig)

    def series(metric, version):
        return sorted((row for row in data if row["metric"] == metric and row["version"] == version),
                      key=lambda row: int(row["size_bytes"]))

    def curve(metric, title, label, filename, log=False):
        fig, axes = plt.subplots(figsize=(7.4, 4.3))
        for version in COLORS:
            rows = series(metric, version)
            x = [int(row["size_bytes"]) for row in rows]
            y = [float(row["median"]) for row in rows]
            axes.plot(x, y, label=version, color=COLORS[version], marker=MARKERS[version], linewidth=1.8)
        axes.set(xlabel="Tamanho do texto UTF-8 por mensagem (B)", ylabel=label, title=title, xscale="log")
        if log:
            axes.set_yscale("log")
        axes.set_xticks(x, [str(size) for size in x])
        axes.grid(axis="y", alpha=0.27)
        axes.legend()
        finish(fig, filename, "Medianas de statistics.csv")

    curve("tcp_rtt", "Latência de ida e volta por tamanho", "RTT mediano (ms)", "02-latencia")
    curve("encrypt", "Proteção do registo por tamanho", "Tempo mediano (ms)", "03-cifragem", True)
    curve("decrypt", "Recuperação do registo por tamanho", "Tempo mediano (ms)", "04-decifragem", True)
    curve("tcp_goodput", "Débito útil no diálogo TCP", "Débito mediano (MiB/s)", "05-debito")
    curve("tcp_overhead", "Overhead acima do texto útil de ida e volta", "Overhead mediano (B)", "06-overhead", True)

    figure, axes = plt.subplots(figsize=(7.4, 4.3))
    medians = [float(series("handshake", v)[0]["median"]) for v in COLORS]
    bars = axes.bar(list(COLORS), medians, color=list(COLORS.values()), width=0.48)
    axes.set(title="Tempo de negociação TCP, por versão", xlabel="Versão", ylabel="Mediana (ms)", ylim=(0, max(medians)*1.3))
    axes.bar_label(bars, [f"{x:.3f}" for x in medians], padding=5)
    axes.grid(axis="y", alpha=0.27)
    finish(figure, "01-negociacao", "Estatísticas de 30 sessões por versão")

    samples = defaultdict(list)
    for row in read(ROOT / "results/raw" / args.run / "performance.csv"):
        if row["metric"] == "handshake":
            samples[row["version"]].append(float(row["value"]) / 1e6)
    figure, axes = plt.subplots(figsize=(7.4, 4.3))
    boxes = axes.boxplot([samples[v] for v in COLORS], tick_labels=list(COLORS), patch_artist=True)
    for box, color in zip(boxes["boxes"], COLORS.values(), strict=True):
        box.set_facecolor(color)
        box.set_alpha(0.34)
    axes.set(title="Distribuição dos tempos de negociação", xlabel="Versão", ylabel="Duração (ms)")
    axes.grid(axis="y", alpha=0.27)
    finish(figure, "07-distribuicao", "30 amostras por versão · pontos extremos preservados")

    rows = read(ROOT / "results/raw" / args.run / "security.csv")

    def all_observed(e, scenario, version, expected):
        selected = [r for r in rows if (r["experiment"], r["scenario"], r["version"]) == (e, scenario, version)]
        return len(selected) == 3 and all(r["observed"] == expected for r in selected)

    checks = [
        ("Recuperação legítima", "E01", "bytes recuperados nos dois sentidos", "14/14"),
        ("Sem blocos repetidos na amostra", "E02", "blocos duplicados entre oito blocos de dados", "0"),
        ("Rejeita repetição local", "E04", "segunda entrega do mesmo registo local", "rejeitado"),
        ("Rejeita primeira chave fora da política SPKI", "E06",
         "primeiro CSR válido de Agent1 com chave fora do provisionamento", "rejeitado"),
        ("Rejeita certificado de outra CA", "E07", "CA desconhecida", "rejeitado"),
        ("Rejeita outra versão no codec", "E10", "versão incompatível no codec", "rejeitado"),
    ]
    values = [[int(all_observed(*case[1:3], v, case[3])) for v in COLORS] for case in checks]
    figure, axes = plt.subplots(figsize=(8.2, 4.4))
    axes.set(xlim=(-0.5, 1.5), ylim=(len(checks) - 0.5, -0.5))
    axes.set_xticks(range(2), COLORS)
    axes.set_yticks(range(len(checks)), [case[0] for case in checks])
    axes.set(xlabel="Versão", title="Propriedades observadas na amostra")
    for row, cells in enumerate(values):
        for column, observed in enumerate(cells):
            axes.add_patch(Rectangle((column - 0.5, row - 0.5), 1, 1,
                                     facecolor="#d7e7f0" if observed else "#f3dfd1", edgecolor="white"))
            axes.text(column, row, "Observada" if observed else "Ausente", ha="center", va="center", fontsize=9)
    finish(figure, "08-matriz", "security.csv · 3 repetições por cenário e versão")
    print(f"Matplotlib {matplotlib.__version__}: 8 PNG e 8 PDF.")


if __name__ == "__main__":
    main()
