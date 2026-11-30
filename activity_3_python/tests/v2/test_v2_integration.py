import csv
import json
import secrets
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from socket import socket
from typing import Iterator

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey, RSAPublicKey
from cryptography.hazmat.primitives.serialization import Encoding

from common import certificates, storage, transport
from common.crypto_utils import generate_key, public_key_fingerprint
from common.errors import ProtocolError
from common.protocol import MAX_DOCUMENT, decode_binary, encode_binary
from demo import ACTIVITY, _listener, read_events, run_demo
from v2 import authentication as auth
from v2 import protocol as wire, provisioning


def _password() -> bytes:
    return secrets.token_urlsafe(24).encode("ascii")


@contextmanager
def listener(args: list[str], logfile: Path, password: bytes) -> Iterator[tuple[tuple[str, int], subprocess.Popen[bytes]]]:
    with logfile.open("xb") as output:
        child = subprocess.Popen(
            [sys.executable, *args, "--password-stdin", "--timeout", "4", "--protocol", "v2"],
            stdin=subprocess.PIPE, stdout=output, stderr=subprocess.STDOUT, cwd=ACTIVITY,
        )
    try:
        assert child.stdin is not None
        with child.stdin:
            child.stdin.write(password + b"\n")
        yield _listener(logfile, child), child
    finally:
        if child.poll() is None:
            # The Windows venv launcher may own the actual Python child.
            if sys.platform == "win32":
                subprocess.run(["taskkill.exe", "/PID", str(child.pid), "/T", "/F"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
            else:
                child.kill()
            child.wait(timeout=5)


def test_two_independent_sessions_in_three_processes(tmp_path: Path) -> None:
    ids, issuers, first_ciphertexts = set(), set(), set()
    for _ in range(2):
        evidence, passed = run_demo(tmp_path / "runtime", tmp_path / "evidence", "v2")
        assert passed
        with (evidence / "validation_results.csv").open(encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file))
        assert len(rows) == 13 and {case["Estado"] for case in rows} == {"PASS"}
        logs = {role: read_events(evidence / f"{role}.jsonl") for role in ("Controller", "Agent1", "Agent2")}
        assert len({log[0]["pid"] for log in logs.values()}) == 3
        assert sum(r["event"] == "message_recovered" for log in logs.values() for r in log) == 6
        for role in ("Agent1", "Agent2"):
            assert sum(r["event"] == "session_confirmed" for r in logs[role]) == 1
        first = next(r for r in logs["Agent2"] if r["event"] == "message_sent")
        ids.add(first["session"])
        first_ciphertexts.add(first["wire_sha256"])
        issuers.add(logs["Controller"][0]["sha256"])
    assert len(ids) == len(first_ciphertexts) == len(issuers) == 2


def test_administrative_cli_provisions_and_keeps_the_v2_store(tmp_path: Path) -> None:
    ca, agent = tmp_path / "ca", tmp_path / "Agent1"
    ca_password, agent_password = _password(), _password()

    def invoke(password: bytes, *args: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [sys.executable, *args, "--protocol", "v2", "--password-stdin"],
            input=password + b"\n", capture_output=True, cwd=ACTIVITY, timeout=15,
        )

    assert invoke(ca_password, "src/controller.py", "init", "--store", str(ca)).returncode == 0
    created = invoke(agent_password, "src/agent.py", "provision", "--agent-id", "Agent1", "--store", str(agent))
    assert created.returncode == 0
    fingerprint = json.loads(created.stdout)["spki_sha256"]
    assert invoke(ca_password, "src/controller.py", "authorize", "--agent-id", "Agent1",
                  "--store", str(ca), "--fingerprint", fingerprint).returncode == 0
    assert invoke(ca_password, "src/controller.py", "authorize", "--agent-id", "Agent1",
                  "--store", str(ca), "--fingerprint", public_key_fingerprint(generate_key().public_key())).returncode == 1
    assert provisioning.required_fingerprint(ca / "v2", "Agent1") == fingerprint
    assert (ca / "v2" / storage.ROOT_FILE).is_file() and not (ca / storage.ROOT_FILE).exists()
    assert (agent / "v2" / storage.AGENT_KEY).is_file() and not (agent / storage.AGENT_KEY).exists()


def test_negative_unauthorized_registrations_and_v1_downgrade(tmp_path: Path) -> None:
    ca, logfile, password = tmp_path / "ca", tmp_path / "controller.jsonl", _password()
    storage.controller_identity(ca / "v2", password, initialize=True)
    authorized = generate_key()
    provisioning.authorize(ca / "v2", "Agent1", public_key_fingerprint(authorized.public_key()))
    with listener(["src/controller.py", "serve", "--store", str(ca), "--port", "0", "--max-requests", "4"],
                  logfile, password) as (endpoint, child):
        for identity, key, expected in (
            ("Agent2", generate_key(), "ERROR"), ("Agent1", generate_key(), "ERROR"),
            ("Agent1", authorized, "REGISTER_RESPONSE"),
        ):
            with transport.open_connection(endpoint, 4) as connection:
                csr = certificates.create_csr(identity, key).public_bytes(Encoding.DER)
                wire.send(connection, "REGISTER_REQUEST", agent_id=identity, csr=encode_binary(csr))
                assert wire.expect(connection, expected).kind == expected
        with transport.open_connection(endpoint, 4) as connection:
            transport.send(connection, "REGISTER_REQUEST", agent_id="Agent1",
                           csr=encode_binary(certificates.create_csr("Agent1", authorized).public_bytes(Encoding.DER)))
            with pytest.raises(ProtocolError):
                transport.expect(connection, "REGISTER_RESPONSE")
        assert child.wait(timeout=10) == 0
    entries = read_events(logfile)
    assert sum(r["event"] == "registration_rejected" for r in entries) == 3
    assert sum(r["event"] == "authorization_verified" for r in entries) == 1
    assert sum(r["event"] == "certificate_issued" for r in entries) == 1


def _bad_finish(
    connection: socket, identifier: str, own: x509.Certificate, own_key: RSAPrivateKey, challenge: bytes,
) -> None:
    reply = wire.expect(connection, "SERVER_HELLO", session=identifier)
    peer = x509.load_der_x509_certificate(decode_binary(reply.text("certificate"), MAX_DOCUMENT))
    peer_key = peer.public_key()
    assert isinstance(peer_key, RSAPublicKey)
    hello = auth.hello_transcript(
        identifier, own.fingerprint(hashes.SHA256()).hex(), peer.fingerprint(hashes.SHA256()).hex(),
        challenge, decode_binary(reply.text("challenge"), 32),
    )
    envelope = auth.wrap_master(peer_key, hello, secrets.token_bytes(32))
    signature = auth.sign(own_key, "Agent1", auth.auth_transcript(hello, envelope))
    wire.send(connection, "CLIENT_AUTH", session=identifier, envelope=encode_binary(envelope), signature=encode_binary(signature))
    wire.expect(connection, "SERVER_AUTH", session=identifier)
    wire.send(connection, "CLIENT_FINISH", session=identifier, confirmation=encode_binary(bytes(32)))


@pytest.mark.parametrize("failure", ["legacy", "invalid-certificate", "premature-application", "wrong-confirmation"])
def test_negative_peer_process_closes_without_application(tmp_path: Path, failure: str) -> None:
    root_key = generate_key()
    root = certificates.create_root(root_key)
    store = tmp_path / "Agent2"
    password = _password()
    key = storage.agent_key(store / "v2", password)
    storage.save_agent_certificate(store / "v2", certificates.issue_agent("Agent2", key.public_key(), root, root_key))
    (store / "v2" / storage.TRUSTED_ROOT).write_bytes(root.public_bytes(Encoding.PEM))
    other = generate_key() if failure == "invalid-certificate" else root_key
    issuer = certificates.create_root(other) if failure == "invalid-certificate" else root
    client = generate_key()
    cert = certificates.issue_agent("Agent1", client.public_key(), issuer, other)
    encoded = encode_binary(cert.public_bytes(Encoding.DER))
    identifier, challenge = secrets.token_hex(16), secrets.token_bytes(32)
    logfile = tmp_path / "agent.jsonl"
    with listener(["src/agent.py", "listen", "--store", str(store), "--port", "0", "--demo"],
                  logfile, password) as (endpoint, child):
        with transport.open_connection(endpoint, 4) as connection:
            if failure == "legacy":
                transport.send(connection, "CERTIFICATE_EXCHANGE", session=identifier, certificate=encoded)
            elif failure == "premature-application":
                wire.send(connection, "ENCRYPTED_MESSAGE", session=identifier, source="Agent1",
                          destination="Agent2", sequence=0, ciphertext="AA==")
            else:
                wire.send(connection, "CLIENT_HELLO", session=identifier, suite=wire.SUITE,
                          certificate=encoded, challenge=encode_binary(challenge))
                if failure == "wrong-confirmation":
                    _bad_finish(connection, identifier, cert, client, challenge)
            assert transport.receive_frame(connection) is None
        assert child.wait(timeout=10) == 1
    entries = read_events(logfile)
    assert any(r["event"] == "session_failed" for r in entries)
    assert all(r["event"] not in {"session_confirmed", "message_sent", "message_recovered"} for r in entries)
