import csv
import secrets
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import pytest
from cryptography.hazmat.primitives.serialization import Encoding

from agent import enroll
from common import certificates, storage, transport
from common.crypto_utils import generate_key
from common.errors import CertificateError, StorageError
from common.protocol import encode_binary
from demo import ACTIVITY, _listener, read_events, run_demo


@contextmanager
def controller_process(store: Path, log: Path, limit: int, *, initialize: bool = True,
                       password: bytes | None = None) -> Iterator[tuple[str, int]]:
    args = [
        sys.executable, "src/controller.py", "serve", "--store", str(store),
        "--port", "0", "--timeout", "3", "--max-requests", str(limit), "--password-stdin", "--protocol", "v1",
    ]
    if initialize:
        args.append("--initialize")
    with log.open("xb") as output, subprocess.Popen(
        args, cwd=ACTIVITY, stdin=subprocess.PIPE, stdout=output, stderr=subprocess.STDOUT,
    ) as child:
        try:
            assert child.stdin is not None
            with child.stdin:
                child.stdin.write((password or secrets.token_urlsafe(24).encode("ascii")) + b"\n")
            yield _listener(log, child)
            assert child.wait(timeout=10) == 0
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)


def test_three_processes_exchange_multiple_messages_over_tcp(tmp_path: Path) -> None:
    evidence, passed = run_demo(tmp_path / "runtime", tmp_path / "evidence", "v1")
    assert passed
    with (evidence / "validation_results.csv").open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 10 and {row["Estado"] for row in rows} == {"PASS"}
    logs = {role: read_events(evidence / f"{role}.jsonl") for role in ("Controller", "Agent1", "Agent2")}
    assert len({log[0]["pid"] for log in logs.values()}) == 3
    assert sum(row["event"] == "message_recovered" for log in logs.values() for row in log) == 6
    assert any(row["event"] == "message_recovered" and row["size"] == 0 for row in logs["Agent1"])
    runtime = tmp_path / "runtime" / evidence.name
    assert (runtime / "Controller" / storage.ISSUANCE_DB).is_file()
    assert len(list(runtime.rglob("agent.key"))) == 2
    assert not list(runtime.rglob("*session.key"))


def test_controller_rejects_bad_requests_then_issues_valid_certificate(tmp_path: Path) -> None:
    output = tmp_path / "controller.jsonl"
    with controller_process(tmp_path / "ca", output, 4) as endpoint:
        with transport.open_connection(endpoint, 3) as connection:
            connection.sendall(transport.PREFIX.pack(1) + b"{")
            assert transport.expect(connection, "ERROR").fields["code"] == "request_rejected"
        with transport.open_connection(endpoint, 3) as connection:
            transport.send(connection, "REGISTER_REQUEST", agent_id="Agent1", csr="bad%%")
            assert transport.expect(connection, "ERROR").fields["code"] == "request_rejected"
        bad = certificates.create_csr("Agent3", generate_key())
        with transport.open_connection(endpoint, 3) as connection:
            transport.send(connection, "REGISTER_REQUEST", agent_id="Agent3",
                           csr=encode_binary(bad.public_bytes(Encoding.DER)))
            assert transport.expect(connection, "ERROR").fields["code"] == "request_rejected"
        good = certificates.create_csr("Agent1", generate_key())
        with transport.open_connection(endpoint, 3) as connection:
            transport.send(connection, "REGISTER_REQUEST", agent_id="Agent1",
                           csr=encode_binary(good.public_bytes(Encoding.DER)))
            assert transport.expect(connection, "REGISTER_RESPONSE").fields["agent_id"] == "Agent1"
    events = read_events(output)
    assert sum(entry["event"] == "registration_rejected" for entry in events) == 3
    assert sum(entry["event"] == "certificate_issued" for entry in events) == 1


def test_agent_requires_preconfigured_root(tmp_path: Path) -> None:
    with pytest.raises(StorageError, match="Provision"):
        enroll("Agent1", tmp_path, secrets.token_bytes(32), ("127.0.0.1", 1), 1)
    assert not (tmp_path / storage.AGENT_KEY).exists()


def test_agent_refuses_different_root_returned_over_tcp(tmp_path: Path) -> None:
    agent_store = tmp_path / "agent"
    agent_store.mkdir()
    different_root = certificates.create_root(generate_key())
    (agent_store / storage.TRUSTED_ROOT).write_bytes(different_root.public_bytes(Encoding.PEM))
    with controller_process(tmp_path / "ca", tmp_path / "controller.jsonl", 1) as endpoint:
        with pytest.raises(CertificateError, match="provisioned trust anchor"):
            enroll("Agent1", agent_store, secrets.token_bytes(32), endpoint, 3)
    assert not (agent_store / storage.AGENT_CERT).exists()
    assert (agent_store / storage.TRUSTED_ROOT).read_bytes() == different_root.public_bytes(Encoding.PEM)


def test_controller_restart_retains_root_and_registration(tmp_path: Path) -> None:
    ca = tmp_path / "ca"
    password = secrets.token_urlsafe(24).encode("ascii")
    request = certificates.create_csr("Agent1", generate_key())
    previous = None
    for index in range(2):
        with controller_process(ca, tmp_path / f"controller-{index}.jsonl", 1,
                                initialize=index == 0, password=password) as endpoint:
            with transport.open_connection(endpoint, 3) as connection:
                transport.send(connection, "REGISTER_REQUEST", agent_id="Agent1",
                               csr=encode_binary(request.public_bytes(Encoding.DER)))
                response = transport.expect(connection, "REGISTER_RESPONSE")
        if previous is not None:
            assert response == previous
        previous = response
    assert any(entry["event"] == "certificate_reused" for entry in read_events(tmp_path / "controller-1.jsonl"))
