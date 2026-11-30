from pathlib import Path
import secrets
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from supplement import ACTIVITY, identity_preflight, repeated_text_tcp, tamper_cases


def test_multiblock_authentication_rejects_altered_fixtures() -> None:
    rows = list(tamper_cases(samples=1))
    assert len(rows) == 24
    secure = [row for row in rows if row["version"] == "V2"]
    assert all(row["outcome"] == "authentication_rejected" and row["counter_after_invalid"] == 0
               and row["application_delivery"] is False for row in secure)


@pytest.mark.parametrize("version", ["V1", "V2"])
def test_fresh_tcp_records_may_carry_identical_plaintext(version: str) -> None:
    result = repeated_text_tcp(version)
    assert result["application_deliveries"] == 6 and result["port_reopened"]
    assert result["agent1_counters"] == result["agent2_counters"] == ("4,4" if version == "V2" else "")


@pytest.mark.parametrize("version", ["V1", "V2"])
@pytest.mark.parametrize("role", ["Agent1", "Agent2"])
def test_local_certificate_mismatch_stops_before_network(
    tmp_path: Path, version: str, role: str,
) -> None:
    result = identity_preflight(tmp_path, version, role, "mismatched_key")
    assert result["outcome"] == "key_certificate_mismatch" and result["handshake"] == "not_started"


def test_cli_defaults_to_v2(tmp_path: Path) -> None:
    password = secrets.token_urlsafe(32).encode("ascii") + b"\n"
    for args, destination in (
        (["src/controller.py", "init"], "identity/controller.key"),
        (["src/agent.py", "provision", "--agent-id", "Agent1"], "private/agent.key"),
    ):
        store = tmp_path / ("controller" if "init" in args else "agent")
        run = subprocess.run([sys.executable, *args, "--password-stdin", "--store", str(store)],
                             cwd=ACTIVITY, input=password, capture_output=True, timeout=12)
        assert run.returncode == 0
        assert (store / "v2" / destination).is_file()
