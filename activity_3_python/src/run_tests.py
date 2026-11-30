"""Run pytest and publish a summary that contains no assertion values."""

import argparse
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import cryptography
import pytest

from common.evidence import Result, write_results

ACTIVITY = Path(__file__).resolve().parents[1]


def summarize(report: Path) -> list[Result]:
    rows = []
    for case in ET.parse(report).iter("testcase"):
        failure = next((name for name in ("failure", "error", "skipped") if case.find(name) is not None), None)
        module, name = case.get("classname", ""), case.get("name", "")
        node = f"{module}::{name}"
        version = "V2" if "test_v2_" in module else "V1"
        level = "integração" if module.endswith("integration") else "unitário"
        polarity = "negativo" if name.startswith("test_negative_") or (
            version == "V1" and any(term in name for term in (
                "wrong", "mismatch", "unknown", "expired", "tampered", "unexpected", "unauthorized",
                "invalid", "reject", "bad", "requires", "refuses", "limit", "interrupted", "timeout",
                "malformed", "frame_size", "misaligned", "does_not",
            ))
        ) else "funcional"
        rows.append(Result(
            node, f"{version}, {level}, {polarity}", "Concluir sem falha",
            f"{failure or 'passed'} ({case.get('time', '0')} s)",
            "FAIL" if failure else "PASS", "pytest.txt",
        ))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=["all", "v1", "v2"], default="all")
    suite = parser.parse_args().suite
    run = f"test-{suite}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}"
    runtime = ACTIVITY / "runtime" / run
    evidence = ACTIVITY / "evidence" / "v2" / run
    runtime.mkdir(parents=True)
    evidence.mkdir(parents=True)
    xml = runtime / "pytest.xml"
    selection = {"all": [], "v1": ["--ignore=tests/v2"], "v2": ["tests/v2"]}[suite]
    command = ["-m", "pytest", "-c", "pytest.ini", "-q", "--tb=no", "-p", "no:cacheprovider", *selection]
    arguments = [*command, "--basetemp", str(runtime / "temp"), "--junitxml", str(xml)]
    with (runtime / "pytest-output.txt").open("xb") as output:
        completed = subprocess.run([sys.executable, *arguments], cwd=ACTIVITY, stdout=output, stderr=subprocess.STDOUT)
    rows = summarize(xml) if xml.is_file() else []
    if not rows or (completed.returncode and all(row.status == "PASS" for row in rows)):
        rows.append(Result("PYTEST", "Execução da suite", "Código 0 e resultados disponíveis",
                           f"Código {completed.returncode}. Report incompleto.", "FAIL", "pytest.txt"))
    passed = sum(row.status == "PASS" for row in rows)
    failed = len(rows) - passed
    counts = []
    for version in ("V1", "V2"):
        cases = [row for row in rows if row.goal.startswith(version)]
        integration = sum("integração" in row.goal for row in cases)
        negative = sum("negativo" in row.goal for row in cases)
        accepted = sum(row.status == "PASS" for row in cases)
        counts.append(
            f"{version}: {len(cases)} ({accepted} PASS, {len(cases) - accepted} FAIL), "
            f"unit: {len(cases) - integration}, integration: {integration}, negative: {negative}."
        )
    summary = (
        f"Python {sys.version.split()[0]}\ncryptography {cryptography.__version__}\npytest {pytest.__version__}\n"
        f"Comando: {subprocess.list2cmdline(['python', *command, '--basetemp', f'runtime/{run}/temp', '--junitxml', f'runtime/{run}/pytest.xml'])}\n"
        f"Exit: {completed.returncode}\nTotal: {len(rows)}\nPASS: {passed}\nFAIL: {failed}\n"
        + "\n".join(counts) + "\n"
    )
    (evidence / "pytest.txt").write_text(
        summary + "\n" + "".join(f"{row.status} {row.identifier}\n" for row in rows), encoding="utf-8",
    )
    write_results(evidence, rows)
    print(summary, end="")
    print(f"Evidence: {evidence}")
    return 1 if failed or completed.returncode else 0


if __name__ == "__main__":
    raise SystemExit(main())
