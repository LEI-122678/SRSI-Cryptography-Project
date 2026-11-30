"""Export and verify the tracked and unignored academic deliverables."""

import argparse
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from export_review import ROOT, snapshot, validate_archive

ROOT_FILES = {".gitignore", "README.md", "requirements.txt"}
DIRECTORIES = {"activity_1_design", "activity_2_openssl", "activity_3_python", "docs", "experiments", "scripts"}
EXTENSIONS = {".cnf", ".cs", ".csv", ".ini", ".json", ".jsonl", ".md", ".mmd", ".pdf", ".png", ".ps1", ".py", ".svg", ".txt"}
EXCLUDED = {"runtime", "private", "secrets", "credentials", "sensitive", "work", "outputs", "__pycache__", "venv"}
INVENTORY = Path("docs/COMMIT_CANDIDATES.txt")


def eligible_files() -> list[Path]:
    listing = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
    )
    files = sorted({Path(name) for name in listing.decode("utf-8").split("\0") if name}, key=Path.as_posix)
    for path in files:
        if path.as_posix() in ROOT_FILES:
            continue
        if (
            path.is_absolute()
            or len(path.parts) < 2
            or path.parts[0] not in DIRECTORIES
            or any(part.casefold() in EXCLUDED for part in path.parts)
            or any(part.startswith(".") for part in path.parts if part != ".gitkeep")
            or (path.suffix.lower() not in EXTENSIONS and path.name != ".gitkeep")
            or path.name.casefold() == "cryptography-project-sample.pdf"
        ):
            raise ValueError(f"Unapproved deliverable path: {path.as_posix()}")
    return files


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    files = eligible_files()
    listed = (ROOT / INVENTORY).read_text(encoding="utf-8").splitlines()
    if listed != [path.as_posix() for path in files]:
        raise ValueError("The reviewed delivery inventory is out of date")
    expected = snapshot(files)
    if not args.verify:
        with ZipFile(args.archive, "x", compression=ZIP_DEFLATED) as archive:
            for name, data in expected.items():
                archive.writestr(name, data)
    with ZipFile(args.archive) as archive:
        validate_archive(archive, expected)
    print(f"{args.archive.name}: {len(expected)} approved files verified.")


if __name__ == "__main__":
    main()
