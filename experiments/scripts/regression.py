"""Repeat the original protocol tests with outputs scoped to experiments."""
import argparse
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from fixtures import ROOT
from common.evidence import write_results
from run_tests import summarize


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    opts = parser.parse_args()
    tag = f"regression-{uuid4().hex[:8]}"
    runtime = ROOT / "experiments/runtime" / opts.run / tag
    evidence = ROOT / "experiments/evidence" / opts.run / tag
    runtime.mkdir(parents=True, exist_ok=False)
    evidence.mkdir(parents=True, exist_ok=False)
    xml = runtime / "pytest.xml"
    command = ["-m", "pytest", "-c", "pytest.ini", "-q", "--tb=no", "-p", "no:cacheprovider"]
    with (runtime / "pytest-output.txt").open("xb") as out:
        result = subprocess.run(
            [sys.executable, *command, "--basetemp", str(runtime / "temp"), "--junitxml", str(xml)],
            cwd=ROOT / "activity_3_python", stdout=out, stderr=subprocess.STDOUT,
        )
    rows = summarize(xml) if xml.is_file() else []
    write_results(evidence, rows)
    counts = {
        version: sum(row.goal.startswith(version) and row.status == "PASS" for row in rows) for version in ("V1", "V2")
    }
    summary = f"pytest original: {counts['V1']} V1 PASS, {counts['V2']} V2 PASS, exit {result.returncode}."
    (evidence / "pytest.txt").write_text(summary + "\n" + "python " + " ".join(command) +
                                       " --basetemp <runtime>/temp --junitxml <runtime>/pytest.xml\n", encoding="utf-8")
    print(summary)
    return 0 if counts == {"V1": 57, "V2": 47} and result.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
