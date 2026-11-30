import csv
from dataclasses import astuple, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Result:
    identifier: str
    goal: str
    expected: str
    observed: str
    status: str
    evidence: str


def write_results(directory: Path, results: list[Result]) -> None:
    headings = ("ID", "Objetivo", "Esperado", "Observado", "Estado", "Evidência")
    rows = [astuple(result) for result in results]
    with (directory / "validation_results.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(headings)
        writer.writerows(rows)
    markdown = ["# Resultados", "", "| " + " | ".join(headings) + " |", "| --- | --- | --- | --- | --- | --- |"]
    for row in rows:
        markdown.append("| " + " | ".join(value.replace("|", r"\|").replace("\n", " ") for value in row) + " |")
    (directory / "validation_results.md").write_text("\n".join(markdown) + "\n", encoding="utf-8")
