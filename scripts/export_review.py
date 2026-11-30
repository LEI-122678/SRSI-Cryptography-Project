"""Export a review bundle from an explicit per-activity file allowlist."""

import argparse
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
PHASE2 = Path("activity_2_openssl")
PHASE2_FILES = (
    "README.md", "implementation_guide.md", "validation_results.md",
    "security_observations.md", "openssl.cnf", "scripts/Common.ps1",
    "scripts/Pki.ps1", "scripts/Session.ps1", "scripts/Validation.ps1",
    "scripts/run_demo.ps1", "scripts/OpenSslAes.cs", "evidence/reproducibility.txt",
)
PHASE2_EVIDENCE = (
    "environment.txt", "certificates.txt", "commands.txt", "ecb_pattern.txt",
    "messages.txt", "negative_tests.txt", "pki_checks.txt", "run_status.txt",
    "session.txt", "validation_results.csv", "validation_results.md",
)
RUN_NAME = re.compile(r"run-\d{8}T\d{6}Z-[0-9a-f]{8}\Z")
PRIVATE_PEM = re.compile(rb"(?m)^-----BEGIN [A-Z ]*PRIVATE KEY-----\s*$")


def public_runs(activity: Path, filenames: tuple[str, ...]) -> list[Path]:
    return [
        activity / "evidence" / folder.name / name
        for folder in sorted((ROOT / activity / "evidence").iterdir())
        if RUN_NAME.fullmatch(folder.name)
        for name in filenames
    ]


def approved_files(activity: str) -> list[Path]:
    if activity == "openssl":
        return sorted([
            Path("scripts/export_review.py"),
            *(PHASE2 / name for name in PHASE2_FILES),
            *public_runs(PHASE2, PHASE2_EVIDENCE),
        ])
    raise ValueError("Unknown activity")


def snapshot(files: list[Path]) -> dict[str, bytes]:
    content = {}
    for relative in files:
        path = ROOT / relative
        if (
            not path.is_file()
            or path.resolve() != path
            or any(parent.is_symlink() or parent.is_junction() for parent in (path, *path.parents) if parent != ROOT)
        ):
            raise ValueError(f"Unavailable or redirected file: {relative.as_posix()}")
        data = path.read_bytes()
        if PRIVATE_PEM.search(data):
            raise ValueError(f"Private key marker in {relative.as_posix()}")
        content[relative.as_posix()] = data
    return content


def validate_archive(archive: ZipFile, expected: dict[str, bytes]) -> None:
    if sorted(archive.namelist()) != sorted(expected) or archive.testzip() is not None:
        raise ValueError("Archive inventory or CRC does not match")
    for name, original in expected.items():
        if archive.read(name) != original:
            raise ValueError(f"Archived contents differ: {name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("activity", choices=["openssl"])
    parser.add_argument("archive", type=Path)
    parser.add_argument("--verify", action="store_true", help="Validate an existing archive without rewriting it")
    args = parser.parse_args()
    expected = snapshot(approved_files(args.activity))
    if not args.verify:
        with ZipFile(args.archive, "x", compression=ZIP_DEFLATED) as archive:
            for name, content in expected.items():
                archive.writestr(name, content)
    with ZipFile(args.archive) as archive:
        validate_archive(archive, expected)
    print(f"{args.archive.name}: {len(expected)} approved files verified.")


if __name__ == "__main__":
    main()
