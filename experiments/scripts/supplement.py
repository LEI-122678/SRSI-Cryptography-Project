"""Phase 7 defensive checks on new local fixtures."""
import argparse
import contextlib
import io
import json
import secrets
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fixtures import ROOT, csv_writer, peers, pki, tcp_pair
from cryptography.hazmat.primitives.serialization import Encoding
from common import storage, transport
from common.errors import ProtocolError
from common.protocol import decode_binary, encode_binary
from demo import ACTIVITY
from v1 import messaging as legacy_messages, session as legacy
from v2 import handshake, messaging as secure_messages

SIZES = (32, 128, 1024, 32768)
POSITIONS = ("first", "middle", "last")
IDENTITIES = ("Agent1", "Agent2")


def tamper_cases(samples: int = 12):
    for size in SIZES:
        text = ("ação · registo local\n" * (size + 1)).encode("utf-8")[:size].decode("utf-8", errors="ignore")
        text += "x" * (size - len(text.encode("utf-8")))
        for position in POSITIONS:
            for sample in range(1, samples + 1):
                for version in (("V1", "V2") if sample % 2 else ("V2", "V1")):
                    sender, receiver = peers(version)
                    original = sender.seal(text)
                    payload = bytearray(decode_binary(original["ciphertext"], 32784))
                    index = {"first": 0, "middle": len(payload) // 2, "last": len(payload) - 1}[position]
                    payload[index] ^= 1
                    try:
                        restored = receiver.open({**original, "ciphertext": encode_binary(bytes(payload))})
                    except ProtocolError as error:
                        outcome = ("authentication_rejected" if version == "V2" else
                                   "utf8_error" if isinstance(error.__cause__, UnicodeDecodeError) else "padding_error")
                        delivered = False
                    else:
                        delivered = True
                        outcome = "original_delivered" if restored == text else "altered_delivered"
                    sequence = receiver.state.inbound.sequence if version == "V2" else ""
                    if receiver.open(original).encode("utf-8") != text.encode("utf-8"):
                        raise RuntimeError("Original control did not round trip.")
                    yield {"experiment": "E03B", "version": version, "size_bytes": size,
                           "position": position, "sample": sample, "outcome": outcome,
                           "application_delivery": delivered, "counter_after_invalid": sequence}


def repeated_text_tcp(version: str) -> dict:
    _, root, keys, leaves = pki()
    wire = legacy_messages if version == "V1" else secure_messages
    message = "Mensagem legítima repetida"
    with tcp_pair() as (left, right), ThreadPoolExecutor(max_workers=1) as pool:
        destination = left.getpeername()

        def serve():
            session = (legacy.respond(right, leaves[1], root, keys[1]) if version == "V1"
                       else handshake.negotiate(right, "Agent2", leaves[1], root, keys[1]))
            for _ in range(3):
                wire._send_text(right, "Agent2", session, message, False)
                if wire._receive_text(right, "Agent2", session, False) != message:
                    raise RuntimeError("Unexpected application content.")
            if wire._receive_text(right, "Agent2", session, False) is not None:
                raise RuntimeError("Expected normal close.")
            return [session.inbound.sequence, session.outbound.sequence] if version == "V2" else []

        remote = pool.submit(serve)
        session = (legacy.initiate(left, leaves[0], root) if version == "V1"
                   else handshake.negotiate(left, "Agent1", leaves[0], root, keys[0]))
        for _ in range(3):
            if wire._receive_text(left, "Agent1", session, False) != message:
                raise RuntimeError("Unexpected application content.")
            wire._send_text(left, "Agent1", session, message, False)
        wire._disconnect(left, "Agent1", session)
        remote_counters = remote.result(timeout=12)
        own_counters = [session.inbound.sequence, session.outbound.sequence] if version == "V2" else []
    with transport.open_listener(destination):
        pass
    return {"experiment": "E04B", "version": version, "scenario": "fresh_records_same_plaintext",
            "application_deliveries": 6, "agent1_counters": ",".join(map(str, own_counters)),
            "agent2_counters": ",".join(map(str, remote_counters)), "normal_protocol_close": True,
            "port_reopened": True, "duplicate_wire_record": "not_tested"}


def identity_preflight(runtime: Path, version: str, role: str, scenario: str) -> dict:
    _, root, _, leaves = pki()
    store = runtime / f"{version}-{role}-{scenario}"
    identity = store / "v2" if version == "V2" else store
    password = secrets.token_urlsafe(32).encode("ascii")
    storage.agent_key(identity, password)
    (identity / storage.TRUSTED_ROOT).write_bytes(root.public_bytes(Encoding.PEM))
    index = IDENTITIES.index(role)
    # With the wrong password, the local key cannot be loaded. In the other
    # fixture, a valid certificate exists but is for a distinct local test key.
    storage.save_agent_certificate(identity, leaves[index])
    entered = secrets.token_urlsafe(32).encode("ascii") if scenario == "wrong_password" else password
    process = subprocess.run([
        sys.executable, "src/agent.py", "connect" if role == "Agent1" else "listen",
        "--store", str(store), "--protocol", version.lower(), "--password-stdin", "--port", "5002", "--timeout", "2",
    ], cwd=ACTIVITY, input=entered + b"\n", capture_output=True, timeout=12)
    events = [json.loads(line) for line in process.stdout.splitlines()]
    failed = next(event for event in events if event["event"] == "agent_failed")
    reason = ("key_unlock_rejected" if "unlocked" in failed["reason"] else
              "key_certificate_mismatch" if "does not match" in failed["reason"] else "unexpected")
    expected = "key_unlock_rejected" if scenario == "wrong_password" else "key_certificate_mismatch"
    if process.returncode != 1 or reason != expected or any(
        e["event"] in {"listening", "registration_sent", "session_confirmed", "message_sent", "message_recovered"}
        for e in events
    ):
        raise RuntimeError("Identity preflight did not fail closed.")
    return {"experiment": "E05B", "version": version, "role": role, "scenario": scenario,
            "outcome": reason, "exit": process.returncode, "handshake": "not_started",
            "secret_recovery": "not_reached", "application_delivery": False}


def write(path: Path, rows):
    iterator = iter(rows)
    first = next(iterator)
    with path.open("x", encoding="utf-8", newline="") as file:
        writer = csv_writer(file, first.keys())
        writer.writerow(first)
        for row in iterator:
            writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    identifier = f"run-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid4().hex[:8]}"
    public = ROOT / "experiments/results/supplements" / identifier
    private = ROOT / "experiments/runtime" / identifier
    for path in (public, private):
        path.mkdir(parents=True)
    (public / "command.txt").write_text("python experiments/scripts/supplement.py\n", encoding="utf-8")
    print(identifier, flush=True)
    write(public / "E03B.csv", tamper_cases())
    def tcp_rows():
        for sample in range(1, 4):
            for version in ("V1", "V2"):
                with contextlib.redirect_stdout(io.StringIO()):
                    row = repeated_text_tcp(version)
                yield {"sample": sample, **row}
    write(public / "E04B.csv", tcp_rows())
    write(public / "E05B.csv", (identity_preflight(private, version, role, scenario)
          for version in ("V1", "V2") for role in IDENTITIES for scenario in ("wrong_password", "mismatched_key")))
    (public / "status.txt").write_text("Completed: 288 local vectors, 6 TCP dialogs and 8 subprocess preflight checks.\n", encoding="utf-8")


if __name__ == "__main__":
    main()
