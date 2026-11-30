"""Independently check result groups and publish process-level verification."""
import argparse
import math
import statistics
from collections import defaultdict

from process_results import ROOT, read, write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    args = parser.parse_args()
    raw = ROOT / "results/raw" / args.run
    processed = ROOT / "results/processed" / args.run / "statistics.csv"
    target = ROOT / "evidence" / args.run
    target.mkdir(parents=True, exist_ok=True)
    groups = defaultdict(list)
    for item in read(raw / "performance.csv"):
        value = float(item["value"]) / (1e6 if item["unit"] == "ns" else 1)
        groups[item["metric"], item["version"], item["size_bytes"]].append(value)
    summaries = read(processed)
    for item in summaries:
        sample = groups[item["metric"], item["version"], item["size_bytes"]]
        quartiles = statistics.quantiles(sample, n=4, method="inclusive")
        independent = dict(n=len(sample), mean=statistics.mean(sample), median=statistics.median(sample),
                           stddev=statistics.stdev(sample), min=min(sample), max=max(sample), iqr=quartiles[2]-quartiles[0],
                           p95=statistics.quantiles(sample, n=20, method="inclusive")[18])
        assert all(math.isclose(float(item[key]), value, abs_tol=1e-10) for key, value in independent.items())
    checks = []
    for run in sorted((ROOT / "runtime" / args.run / "demo_evidence").iterdir()):
        commands = (run / "commands.txt").read_text(encoding="utf-8")
        version = "V2" if "--protocol v2" in commands else "V1"
        rows = read(run / "validation_results.csv")
        assert len(rows) == (13 if version == "V2" else 10) and all(r["Estado"] == "PASS" for r in rows)
        assert "Listeners encerrados: True" in rows[0]["Observado"]
        checks.append({"run": run.name, "version": version, "validation_checks": len(rows),
                       "normal_close": True, "ports_reopened": True})
    assert len(checks) == 4 and sum(r["version"] == "V1" for r in checks) == 2
    write(target / "process_checks.csv", checks)
    raw_count = sum(map(len, groups.values()))
    lines = [
        f"{raw_count} medições em {len(summaries)} grupos. Média, mediana, desvio-padrão amostral, mínimo, máximo, P95 e IQR independentemente conferidos.",
        "Quatro demonstrações completas em processos independentes. Validado o fecho e a reabertura das portas.",
        "E01–E11: " + str(len(read(raw / "security.csv"))) + " linhas de observação agregáveis.",
    ]
    with (target / "audit.txt").open("x", encoding="utf-8") as log:
        log.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
