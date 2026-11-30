"""Run the three V1 or V2 roles as independent loopback processes."""

import argparse
import hashlib
import json
import os
import secrets
import shutil
import sqlite3
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import cryptography

from common.evidence import Result, write_results
from common.crypto_utils import public_key_fingerprint
from common.errors import LabError
from common.storage import ROOT_FILE, TRUSTED_ROOT, agent_key, controller_identity
from common.transport import open_listener
from v1.messaging import DEMO_MESSAGES
from v2 import provisioning

ACTIVITY = Path(__file__).resolve().parents[1]
ROLES = ("Controller", "Agent1", "Agent2")
PUBLIC_FIELDS = frozenset({
    "role", "event", "status", "pid", "kind", "host", "port", "requests", "peer", "agent_id",
    "subject", "issuer", "serial", "not_before", "not_after", "sha256", "wire_sha256",
    "session", "size", "envelope_bytes", "sequence", "spki_sha256",
})


def new_run_id() -> str:
    return f"run-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}"


def read_events(path: Path) -> list[dict[str, object]]:
    if not path.is_file():
        return []
    events = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True):
        if not line.endswith("\n"):
            continue
        try:
            data = json.loads(line)
        except ValueError:
            continue
        if isinstance(data, dict) and data.get("role") in ROLES:
            events.append({key: value for key, value in data.items() if key in PUBLIC_FIELDS})
    return events


def _listener(path: Path, child: subprocess.Popen[bytes]) -> tuple[str, int]:
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        for entry in read_events(path):
            if entry["event"] == "listening":
                return str(entry["host"]), int(entry["port"])
        if child.poll() is not None:
            break
        time.sleep(0.03)
    raise RuntimeError(f"{path.stem} listener did not become ready.")


def _available(endpoint: tuple[str, int]) -> bool:
    try:
        with open_listener(endpoint):
            pass
        return True
    except OSError:
        return False


def _verify_events(
    logs: dict[str, list[dict[str, object]]], endpoints: list[tuple[str, int]],
    children: dict[str, subprocess.Popen[bytes]], protocol: str = "v1",
) -> list[Result]:
    results = []

    def record(identifier: str, goal: str, expected: str, observed: str, ok: bool, source: str) -> None:
        results.append(Result(identifier, goal, expected, observed, "PASS" if ok else "FAIL", source))

    def events(role: str, operation: str) -> list[dict[str, object]]:
        return [entry for entry in logs[role] if entry.get("event") == operation]

    role_pids = {role: {entry.get("pid") for entry in log} for role, log in logs.items()}
    pids = set().union(*role_pids.values())
    independent = len(pids) == 3 and all(
        len(values) == 1 and all(entry.get("role") == role for entry in logs[role])
        for role, values in role_pids.items()
    ) and len({child.pid for child in children.values()}) == 3
    exits = {role: child.returncode for role, child in children.items()}
    all_closed = all(_available(endpoint) for endpoint in endpoints)
    record("D01", "Processos e TCP loopback", "3 PID distintos, saída 0 e 2 listeners encerrados",
           f"PID distintos: {len(pids)}. Saídas: {exits}. Listeners encerrados: {all_closed}.",
           independent and all(code == 0 for code in exits.values())
           and len(endpoints) == 2 and all_closed, "Controller.jsonl, Agent1.jsonl, Agent2.jsonl")
    issued = events("Controller", "certificate_issued")
    serials = {entry.get("serial") for entry in issued}
    registered = [entry for role in ROLES[1:] for entry in events(role, "registration_validated")]
    pki = len(issued) == len(registered) == len(serials) == 2
    pki = pki and {entry.get("sha256") for entry in issued} == {entry.get("sha256") for entry in registered}
    peers = [
        (role, entry.get("peer")) for role in ROLES[1:] for entry in events(role, "peer_certificate_validated")
    ]
    record("D02", "Emissão e validação dos certificados", "2 séries distintas e validação dos dois pares",
           f"Emitidos: {len(issued)}. Séries distintas: {len(serials)}. Validações dos pares: {len(peers)}.",
           pki and peers == [("Agent1", "Agent2"), ("Agent2", "Agent1")], "Controller.jsonl, Agent1.jsonl, Agent2.jsonl")

    wrapped = events("Agent1", "session_key_sent")
    unwrapped = events("Agent2", "session_key_recovered")
    session_id = wrapped[0]["session"] if len(wrapped) == 1 else None
    envelope = len(wrapped) == len(unwrapped) == 1 and wrapped[0].get("envelope_bytes") == unwrapped[0].get("envelope_bytes") == 256
    envelope = envelope and unwrapped[0].get("session") == session_id
    record("D03", "Transporte RSA da chave de sessão", "Envelope de 256 bytes aceite na mesma sessão",
           f"Envelopes enviados: {len(wrapped)}. Recuperados: {len(unwrapped)}. Sessão comum: {envelope}.",
           envelope, "Agent1.jsonl, Agent2.jsonl")
    for offset, (sender, text) in enumerate(DEMO_MESSAGES, start=1):
        receiver = "Agent1" if sender == "Agent2" else "Agent2"
        turn = (offset - 1) // 2
        sent = events(sender, "message_sent")
        recovered = events(receiver, "message_recovered")
        original = text.encode("utf-8")
        digest = hashlib.sha256(original).hexdigest()
        match = (
            len(sent) == len(recovered) == 3
            and sent[turn].get("sha256") == recovered[turn].get("sha256") == digest
            and sent[turn].get("wire_sha256") == recovered[turn].get("wire_sha256")
            and sent[turn].get("session") == recovered[turn].get("session") == session_id
        )
        record(f"D{offset + 3:02}", f"Mensagem {offset}, {sender} para {receiver}",
               f"{len(original)} bytes UTF-8 recuperados integralmente",
               f"Correspondência do conteúdo e do texto cifrado: {match}.",
               match, f"{sender}.jsonl, {receiver}.jsonl")
    close = all(len(events(role, "session_closed")) == 1 for role in ROLES[1:])
    close = close and len(events("Agent1", "disconnect_completed")) == len(events("Agent2", "disconnect_acknowledged")) == 1
    if close and protocol == "v2":
        close = all(entry.get("kind") == "CLOSE_ACK" for role, action in (
            ("Agent1", "disconnect_completed"), ("Agent2", "disconnect_acknowledged"),
        ) for entry in events(role, action))
    record("D10", "Encerramento da sessão",
           "CLOSE/CLOSE_ACK autenticados" if protocol == "v2" else "DISCONNECT confirmado pelos dois Agents",
           f"Encerramento confirmado: {close}.", close, "Agent1.jsonl, Agent2.jsonl")
    if protocol == "v2":
        authorized = {entry.get("agent_id") for entry in events("Controller", "authorization_verified")}
        record("D11", "Registo autorizado por SPKI", "Agent1 e Agent2 validados",
               f"Autorizações do Controller: {len(authorized)}.", authorized == {"Agent1", "Agent2"}, "Controller.jsonl")
        milestones = {"peer_authenticated", "session_confirmed", "message_sent", "message_recovered"}
        confirmations = [
            [entry.get("event") for entry in logs[role] if entry.get("event") in milestones] for role in ROLES[1:]
        ]
        authenticated = all(
            steps[:2] == ["peer_authenticated", "session_confirmed"]
            and steps[2:].count("message_sent") == steps[2:].count("message_recovered") == 3
            for steps in confirmations
        )
        authenticated = authenticated and all(
            events(role, "session_confirmed")[0].get("session") == session_id for role in ROLES[1:]
        )
        record("D12", "Autenticação mútua e confirmação HMAC", "Ambos confirmam antes da primeira mensagem de aplicação",
               f"Ordem e sessão confirmadas: {authenticated}.", authenticated, "Agent1.jsonl, Agent2.jsonl")
        ordered = all(
            [entry.get("sequence") for entry in events(role, action)] == [0, 1, 2]
            for role in ROLES[1:] for action in ("message_sent", "message_recovered")
        )
        record("D13", "Contadores independentes", "Aplicação em ordem 0, 1, 2 por direção",
               f"Contadores observados em ordem: {ordered}.", ordered, "Agent1.jsonl, Agent2.jsonl")
    return results


def run_demo(runtime_base: Path, evidence_base: Path, protocol: str = "v1") -> tuple[Path, bool]:
    run_id = new_run_id()
    runtime = runtime_base.resolve() / run_id
    evidence = evidence_base.resolve() / run_id
    runtime.mkdir(parents=True, exist_ok=False)
    evidence.mkdir(parents=True, exist_ok=False)
    raw = runtime / "logs"
    raw.mkdir()
    children: dict[str, subprocess.Popen[bytes]] = {}
    endpoints: list[tuple[str, int]] = []
    commands = []
    results: list[Result] = []
    start_time = time.monotonic()
    passwords = {role: secrets.token_urlsafe(32).encode("ascii") for role in ROLES}

    def launch(role: str, args: list[str]) -> subprocess.Popen[bytes]:
        full_args = [*args, "--password-stdin", "--timeout", "8", "--protocol", protocol]
        commands.append(subprocess.list2cmdline(["python", *full_args]))
        with (raw / f"{role}.jsonl").open("xb") as log:
            child = subprocess.Popen(
                [sys.executable, *full_args], cwd=ACTIVITY,
                stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT,
            )
        children[role] = child
        assert child.stdin is not None
        with child.stdin:
            child.stdin.write(passwords[role] + b"\n")
        return child

    def location(path: Path) -> str:
        return str(path.relative_to(ACTIVITY)) if path.is_relative_to(ACTIVITY) else str(path)

    try:
        ca = runtime / "Controller"
        ca_store = ca / "v2" if protocol == "v2" else ca
        if protocol == "v2":
            controller_identity(ca_store, passwords["Controller"], initialize=True)
            commands.append("Local API: provision Controller V2 identity.")
            for role in ROLES[1:]:
                provisioned = agent_key(runtime / role / "v2", passwords[role])
                provisioning.authorize(ca_store, role, public_key_fingerprint(provisioned.public_key()))
                commands.append(f"Local API: create Agent key and authorize public SPKI for {role}.")
        controller = launch("Controller", [
            "src/controller.py", "serve", "--initialize", "--store", location(ca), "--port", "0", "--max-requests", "2",
        ])
        ca_endpoint = _listener(raw / "Controller.jsonl", controller)
        endpoints.append(ca_endpoint)
        for role in ROLES[1:]:
            agent_store = runtime / role
            if protocol == "v2":
                agent_store = agent_store / "v2"
            agent_store.mkdir(exist_ok=protocol == "v2")
            shutil.copyfile(ca_store / ROOT_FILE, agent_store / TRUSTED_ROOT)
        two = launch("Agent2", [
            "src/agent.py", "listen", "--store", location(runtime / "Agent2"), "--port", "0",
            "--controller-port", str(ca_endpoint[1]), "--accept-timeout", "15", "--demo",
        ])
        agent_endpoint = _listener(raw / "Agent2.jsonl", two)
        endpoints.append(agent_endpoint)
        launch("Agent1", [
            "src/agent.py", "connect", "--store", location(runtime / "Agent1"),
            "--port", str(agent_endpoint[1]), "--controller-port", str(ca_endpoint[1]), "--demo",
        ])
        for child in children.values():
            child.wait(timeout=25)
        logs = {role: read_events(raw / f"{role}.jsonl") for role in ROLES}
        results = _verify_events(logs, endpoints, children, protocol)
    except (LabError, OSError, RuntimeError, sqlite3.Error, ValueError, subprocess.TimeoutExpired) as error:
        results.append(Result("D00", "Execução completa", "Três processos concluídos",
                              f"Execução interrompida ({type(error).__name__}).", "FAIL", "run_status.txt"))
    finally:
        for child in children.values():
            if child.poll() is None:
                if os.name == "nt":
                    try:
                        subprocess.run(
                            ["taskkill.exe", "/PID", str(child.pid), "/T", "/F"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5, check=True,
                        )
                    except (OSError, subprocess.SubprocessError):
                        child.terminate()
                else:
                    child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=5)
        for role in ROLES:
            entries = read_events(raw / f"{role}.jsonl")
            (evidence / f"{role}.jsonl").write_text(
                "".join(json.dumps(entry, sort_keys=True) + "\n" for entry in entries), encoding="utf-8",
            )
        (evidence / "commands.txt").write_text("\n".join(commands) + "\n", encoding="utf-8")
        (evidence / "environment.txt").write_text(
            f"Python {sys.version.split()[0]}\ncryptography {cryptography.__version__}\n", encoding="utf-8",
        )
    write_results(evidence, results)
    completed = bool(results) and all(item.status == "PASS" for item in results)
    (evidence / "run_status.txt").write_text(
        f"{'PASS' if completed else 'FAIL'}. {len(results)} verificações. {time.monotonic() - start_time:.3f} s.\n",
        encoding="utf-8",
    )
    return evidence, completed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-base", type=Path, default=ACTIVITY / "runtime")
    parser.add_argument("--evidence-base", type=Path)
    parser.add_argument("--protocol", choices=["v1", "v2"], default="v2", help="Wire protocol (default: v2)")
    args = parser.parse_args()
    default = ACTIVITY / "evidence"
    if args.protocol == "v2":
        default /= "v2"
    evidence, passed = run_demo(args.runtime_base, args.evidence_base or default, args.protocol)
    print(f"{'PASS' if passed else 'FAIL'}: {evidence}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
