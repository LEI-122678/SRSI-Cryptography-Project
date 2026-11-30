"""Build or validate the V1/V2 review ZIP without runtime artifacts."""

import argparse
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from export_review import ROOT, RUN_NAME, public_runs, snapshot, validate_archive

ACTIVITY = Path("activity_3_python")
FILES = (
    "README.md", "implementation_guide.md", "protocol_format.md",
    "security_observations.md", "validation_results.md", "pytest.ini",
    "scripts/run_demo.ps1", "scripts/run_tests.ps1",
    "src/agent.py", "src/controller.py", "src/demo.py", "src/run_tests.py",
    "src/common/certificates.py", "src/common/cli.py", "src/common/crypto_utils.py",
    "src/common/errors.py", "src/common/evidence.py", "src/common/protocol.py",
    "src/common/storage.py", "src/common/transport.py", "src/v1/messaging.py", "src/v1/session.py",
    "tests/test_certificates.py", "tests/test_crypto.py", "tests/test_integration.py",
    "tests/test_protocol.py", "tests/test_transport.py", "evidence/reproducibility.txt",
)
V2_FILES = (
    "src/v2/authentication.py", "src/v2/handshake.py", "src/v2/key_schedule.py",
    "src/v2/messaging.py", "src/v2/protocol.py", "src/v2/provisioning.py", "src/v2/session.py",
    "tests/v2/test_v2_crypto.py", "tests/v2/test_v2_integration.py", "tests/v2/test_v2_records.py",
    "docs/v2/README.md", "docs/v2/specification.md", "docs/v2/protocol_format.md",
    "docs/v2/implementation_guide.md", "docs/v2/threat_model.md", "docs/v2/validation_results.md",
    "evidence/v2/audit.txt",
)
V2_DIAGRAMS = ("registration", "handshake", "records")
DEMO_EVIDENCE = (
    "Controller.jsonl", "Agent1.jsonl", "Agent2.jsonl", "commands.txt",
    "environment.txt", "run_status.txt", "validation_results.csv", "validation_results.md",
)
TEST_EVIDENCE = ("pytest.txt", "validation_results.csv", "validation_results.md")
TEST_NAME = re.compile(r"test-\d{8}T\d{6}Z-[0-9a-f]{8}\Z")
V2_TEST_NAME = re.compile(r"test-(?:all|v1|v2)-\d{8}T\d{6}Z-[0-9a-f]{8}\Z")


def v2_evidence() -> list[Path]:
    directory = ACTIVITY / "evidence" / "v2"
    return [
        directory / folder.name / name
        for folder in (ROOT / directory).iterdir()
        for pattern, filenames in ((RUN_NAME, DEMO_EVIDENCE), (V2_TEST_NAME, TEST_EVIDENCE))
        if pattern.fullmatch(folder.name)
        for name in filenames
    ]


def approved_files() -> list[Path]:
    return sorted([
        Path("requirements.txt"),
        Path("scripts/export_review.py"),
        Path("scripts/export_python_review.py"),
        *(ACTIVITY / name for name in FILES),
        *(ACTIVITY / name for name in V2_FILES),
        *(ACTIVITY / "docs/v2/diagrams" / f"{name}.{extension}"
          for name in V2_DIAGRAMS for extension in ("mmd", "svg", "pdf")),
        *v2_evidence(),
        *public_runs(ACTIVITY, DEMO_EVIDENCE),
        *(
            ACTIVITY / "evidence" / folder.name / name
            for folder in (ROOT / ACTIVITY / "evidence").iterdir()
            if TEST_NAME.fullmatch(folder.name)
            for name in TEST_EVIDENCE
        ),
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    expected = snapshot(approved_files())
    if not args.verify:
        with ZipFile(args.archive, "x", compression=ZIP_DEFLATED) as archive:
            for name, content in expected.items():
                archive.writestr(name, content)
    with ZipFile(args.archive) as archive:
        validate_archive(archive, expected)
    print(f"{args.archive.name}: {len(expected)} approved files verified.")


if __name__ == "__main__":
    main()
