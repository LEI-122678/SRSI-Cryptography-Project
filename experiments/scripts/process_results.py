"""Validate and aggregate the public campaign CSV files."""
import argparse
import csv
import json
import math
import statistics as stats
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIZES = {16, 64, 256, 1024, 4096, 16384, 32768}
PROPERTIES = {
    "E01": ("Funcionalidade", "Ambas recuperam bytes", "Comparação binária de ida e volta", "Diálogo de eco TCP"),
    "E02": ("Padrões", "ECB repete blocos, GCM varia com nonce", "Valores dos blocos analisados localmente", "Amostra de oito blocos por registo"),
    "E03": ("Integridade", "GCM autentica alterações", "Erros ocasionais da V1 não são autenticação", "Vetores locais. Fecho TCP não medido"),
    "E04": ("Replay", "A V2 usa um contador de receção", "Segunda entrega ao receptor local", "Reação TCP à repetição não medida"),
    "E05": ("Autenticação", "PSS verifica posse nos dois papéis", "Na V1, o destinatário RSA e o iniciador têm condições diferentes", "Verificador e leitura do fluxo. Sem sessão de impersonação"),
    "E06": ("Registo", "A V2 exige SPKI prévio", "Aceitação inicial e substituição são casos distintos", "Política do Controller exercitada localmente"),
    "E07": ("Validação X.509", "Ambas exigem a mesma cadeia e perfil", "Propriedade comum", "Certificados descartáveis"),
    "E08": ("Sessão e direção", "A V2 autentica contexto", "Rejeitar uma sessão por cabeçalho não prova vinculação criptográfica", "Ensaios do receptor local"),
    "E09": ("Fecho", "A V2 protege o controlo com GCM", "EOF físico distingue-se de fecho autenticado", "Controlos no receptor. Fecho legítimo nos demos"),
    "E10": ("Versão", "Os codecs rejeitam outra versão", "A configuração é fixa, sem fallback", "Formato local e integrações defensivas da regressão"),
    "E11": ("Sigilo futuro", "RSA estático preserva acesso posterior a um envelope", "Recuperação tardia pelo titular da fixture", "Sem captura nem extração de chaves"),
}


def quantile(values, fraction):
    ordered = sorted(values)
    index = (len(ordered) - 1) * fraction
    lower = math.floor(index)
    upper = math.ceil(index)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (index - lower)


def summary(values):
    return {
        "n": len(values), "mean": stats.mean(values), "median": stats.median(values),
        "stddev": stats.stdev(values), "min": min(values), "max": max(values),
        "p95": quantile(values, 0.95), "iqr": quantile(values, 0.75) - quantile(values, 0.25),
    }


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write(path, rows):
    with path.open("x", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def statistics(data):
    groups = defaultdict(dict)
    for row in data:
        metric, version, size, sample = (row[column] for column in ("metric", "version", "size_bytes", "sample"))
        raw_unit, value = row["unit"], float(row["value"])
        if not math.isfinite(value) or value < 0:
            raise ValueError("Invalid benchmark measurement.")
        if raw_unit == "ns":
            value, raw_unit = value / 1e6, "ms"
        key = metric, int(size), version, raw_unit
        if sample in groups[key]:
            raise ValueError("Duplicate benchmark sample.")
        groups[key][sample] = value

    counts = {"encrypt": 1000, "decrypt": 1000, "tcp_rtt": 100, "tcp_wire": 100, "tcp_overhead": 100,
              "tcp_goodput": 100, "handshake": 30, "registration": 30, "process_total": 2,
              "pss_sign": 30, "pss_verify": 30, "oaep_wrap": 30, "oaep_unwrap": 30, "hkdf_schedule": 30}
    sized = {name for name, n in counts.items() if n in (100, 1000)}
    component = {"pss_sign", "pss_verify", "oaep_wrap", "oaep_unwrap", "hkdf_schedule"}
    expected = {(name, size, version) for name in counts for size in (SIZES if name in sized else {0})
                for version in (("V2",) if name in component else ("V1", "V2"))}
    if {(metric, size, version) for metric, size, version, _ in groups} != expected:
        raise ValueError("Missing or unexpected benchmark configuration.")
    rows = []
    for (metric, size, version, unit), samples in sorted(groups.items()):
        if set(samples) != {str(index) for index in range(counts[metric])}:
            raise ValueError(f"Wrong sample inventory for {metric}/{version}/{size}.")
        rows.append({"metric": metric, "version": version, "size_bytes": size, "unit": unit,
                     **summary(list(samples.values()))})
    lookup = {(r["metric"], r["size_bytes"], r["version"]): r for r in rows}
    delta = []
    for row in rows:
        metric, size = row["metric"], row["size_bytes"]
        if row["version"] != "V1":
            continue
        later = lookup[metric, size, "V2"]
        base = row["median"]
        absolute = later["median"] - base
        delta.append({"metric": metric, "size_bytes": size, "unit": row["unit"], "median_v1": base,
                      "median_v2": later["median"], "v2_minus_v1": absolute,
                      "relative_percent": 100 * absolute / base if base else ""})
    return rows, delta


def matrix(data):
    result = []
    for identifier, (property_name, hypothesis, meaning, limit) in PROPERTIES.items():
        row = {"ID": identifier, "Propriedade": property_name, "Hipótese": hypothesis}
        for version in ("V1", "V2"):
            records = [entry for entry in data if entry["experiment"] == identifier and entry["version"] == version]
            if {entry["trial"] for entry in records} != {"1", "2", "3"}:
                raise ValueError(f"Incomplete experimental repetition: {identifier}/{version}.")
            by_scenario = defaultdict(list)
            for entry in records:
                by_scenario[entry["scenario"]].append(entry)
            row[f"Esperado {version}"] = " · ".join(
                f"{name}: {', '.join(sorted({r['expected'] for r in observations}))}"
                for name, observations in by_scenario.items()
            )
            observations = []
            for name, entries in by_scenario.items():
                if identifier == "E03" and entries[0]["unit"] == "vetores":
                    values = f"{sum(int(item['count']) for item in entries)}/96"
                elif identifier == "E01":
                    values = f"{sum(int(item['count']) for item in entries)}/42"
                else:
                    values = ", ".join(f"{value} ({n}×)" for value, n in Counter(item["observed"] for item in entries).items())
                observations.append(f"{name}: {values}")
            row[f"Observado {version}"] = " · ".join(observations)
        row.update({"Repetições": "3 por cenário e versão", "Evidência": f"security.csv · {identifier}",
                    "Interpretação": meaning, "Limitações": limit})
        result.append(row)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    opts = parser.parse_args()
    raw = ROOT / "results/raw" / opts.run
    if not json.loads((raw / "status.json").read_text())["completed"]:
        raise ValueError("Incomplete campaign.")
    aggregate, diff = statistics(read(raw / "performance.csv"))
    security = matrix(read(raw / "security.csv"))
    processed, tables = (ROOT / "results" / folder / opts.run for folder in ("processed", "tables"))
    processed.mkdir(parents=True)
    tables.mkdir(parents=True)
    write(processed / "statistics.csv", aggregate)
    write(tables / "performance_delta.csv", diff)
    write(tables / "security_matrix.csv", security)
    headings = list(security[0])
    lines = ["# Matriz experimental V1–V2", "", f"Fonte: [observações individuais](../../raw/{opts.run}/security.csv).", "",
             "| " + " | ".join(headings) + " |", "| " + " | ".join("---" for _ in headings) + " |"]
    lines.extend("| " + " | ".join(row[name].replace("|", r"\|") for name in headings) + " |" for row in security)
    (tables / "security_matrix.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(aggregate)} statistical groups; {len(diff)} comparisons; {len(security)} experiments.")


if __name__ == "__main__":
    main()
