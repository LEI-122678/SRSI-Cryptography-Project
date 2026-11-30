"""Create and validate a review bundle of public campaign artifacts."""
import argparse
import re
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "scripts"))
from export_review import snapshot, validate_archive

ROOT = Path("experiments")
RUN = re.compile(r"run-\d{8}T\d{6}Z-[0-9a-f]{8}\Z")
ALLOW = {
    "raw": {"environment.json", "command.json", "status.json", "performance.csv", "security.csv"},
    "processed": {"statistics.csv"},
    "tables": {"performance_delta.csv", "security_matrix.csv", "security_matrix.md"},
    "supplements": {"E03B.csv", "E04B.csv", "E05B.csv", "command.txt", "status.txt"},
    "figures": {f"{name}.{extension}" for name in ("01-negociacao", "02-latencia", "03-cifragem", "04-decifragem",
                                                    "05-debito", "06-overhead", "07-distribuicao", "08-matriz")
                for extension in ("pdf", "png")},
}
PUBLIC_EVIDENCE = {"audit.txt", "process_checks.csv", "pytest.txt", "validation_results.csv",
                   "validation_results.md", "statistics_tests.txt"}


def sources() -> list[Path]:
    listed = [ROOT / name for name in (
        "README.md", "methodology.md", "discussion.md", "supplement.md", "requirements-figures.txt", "scripts/fixtures.py",
        "scripts/campaign.py", "scripts/security.py", "scripts/performance.py", "scripts/process_results.py",
        "scripts/figures.py", "scripts/regression.py", "scripts/run_campaign.ps1", "scripts/audit_run.py",
        "scripts/export.py", "scripts/supplement.py", "tests/test_statistics.py", "tests/test_supplement.py",
    )] + [Path("requirements.txt"), Path("scripts/export_review.py")]
    for group, names in ALLOW.items():
        parent = ROOT / "results" / group
        for folder in (PROJECT / parent).iterdir():
            if RUN.fullmatch(folder.name):
                listed.extend(parent / folder.name / name for name in sorted(names) if (folder / name).is_file())
    for file in (PROJECT / ROOT / "evidence").rglob("*"):
        if file.is_file() and file.name in PUBLIC_EVIDENCE:
            relative = file.relative_to(PROJECT)
            if any(part.casefold() in {"runtime", "private", "secrets", ".venv", "__pycache__"} for part in relative.parts):
                raise ValueError("Sensitive evidence path.")
            listed.append(relative)
    return sorted(listed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    content = snapshot(sources())
    if not args.verify:
        with ZipFile(args.archive, "x", compression=ZIP_DEFLATED) as archive:
            for name, data in content.items():
                archive.writestr(name, data)
    with ZipFile(args.archive) as archive:
        validate_archive(archive, content)
    print(f"{len(content)} approved files; contents, inventory and CRC verified.")


if __name__ == "__main__":
    main()
