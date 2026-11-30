"""Timed protection, registration, handshake and application measurements."""
import contextlib
import io
import secrets
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter_ns

from fixtures import SIZES, VERSIONS, csv_writer, peers, pki, tcp_pair
from cryptography.hazmat.primitives.serialization import Encoding
from common import certificates, transport
from common.crypto_utils import public_key_fingerprint
from common.protocol import encode_binary
from controller import handle_registration
from demo import run_demo
from v1 import session as legacy
from v2 import authentication, handshake, key_schedule, protocol, provisioning

COLUMNS = ("metric", "version", "size_bytes", "sample", "value", "unit")


def ordered(index):
    return VERSIONS if index % 2 == 0 else VERSIONS[::-1]


def timed(operation):
    start = perf_counter_ns()
    result = operation()
    return result, perf_counter_ns() - start


def micro(emit):
    for index, size in enumerate(SIZES):
        text = "x" * size
        for version in ordered(index):
            left, right = peers(version)
            for sample in range(-20, 1000):
                fields, cipher = timed(lambda: left.seal(text))
                actual, decipher = timed(lambda: right.open(fields))
                if actual != text:
                    raise RuntimeError("Cryptographic round trip failed.")
                if sample >= 0:
                    emit("encrypt", version, size, sample, cipher, "ns")
                    emit("decrypt", version, size, sample, decipher, "ns")


def setup(emit, runtime):
    ca, root, keys, leaves = pki()
    client_args = (leaves[0], root)
    server_args = (leaves[1], root, keys[1])
    csr = encode_binary(certificates.create_csr("Agent1", keys[0]).public_bytes(Encoding.DER))
    with ThreadPoolExecutor(max_workers=1) as worker:
        for sample in range(-3, 30):
            for version in ordered(sample):
                store = runtime / f"registration-{version}-{sample}"
                store.mkdir()
                flag = version.lower()
                wire = transport if version == "V1" else protocol
                if version == "V2":
                    provisioning.authorize(store, "Agent1", public_key_fingerprint(keys[0].public_key()))
                with tcp_pair() as (left, right):
                    future = worker.submit(handle_registration, right, store, ca, root, flag)
                    start = perf_counter_ns()
                    wire.send(left, "REGISTER_REQUEST", agent_id="Agent1", csr=csr)
                    response = wire.expect(left, "REGISTER_RESPONSE")
                    elapsed = perf_counter_ns() - start
                    future.result(timeout=10)
                    if response.fields["agent_id"] != "Agent1":
                        raise RuntimeError("Wrong registration identity.")
                with tcp_pair() as (left, right):
                    if version == "V1":
                        future = worker.submit(legacy.respond, right, *server_args)
                        client = lambda: legacy.initiate(left, *client_args)
                    else:
                        future = worker.submit(handshake.negotiate, right, "Agent2", *server_args)
                        client = lambda: handshake.negotiate(left, "Agent1", *client_args, keys[0])
                    start = perf_counter_ns()
                    first = client()
                    second = future.result(timeout=10)
                    negotiation = perf_counter_ns() - start
                    if first.identifier != second.identifier:
                        raise RuntimeError("Session identifiers differ.")
                if sample >= 0:
                    emit("registration", version, 0, sample, elapsed, "ns")
                    emit("handshake", version, 0, sample, negotiation, "ns")

        for sample in range(-3, 30):
            master = secrets.token_bytes(32)
            transcript = secrets.token_bytes(64)
            signature, sign_ns = timed(lambda: authentication.sign(keys[0], "Agent1", transcript))
            _, verify_ns = timed(lambda: authentication.verify(keys[0].public_key(), "Agent1", transcript, signature))
            envelope, wrap_ns = timed(lambda: authentication.wrap_master(keys[1].public_key(), transcript, master))
            recovered, unwrap_ns = timed(lambda: authentication.unwrap_master(keys[1], transcript, envelope))
            _, derive_ns = timed(lambda: key_schedule.derive(master, transcript))
            if recovered != master:
                raise RuntimeError("Benchmark OAEP did not round trip.")
            if sample >= 0:
                for name, value in (("pss_sign", sign_ns), ("pss_verify", verify_ns), ("oaep_wrap", wrap_ns),
                                    ("oaep_unwrap", unwrap_ns), ("hkdf_schedule", derive_ns)):
                    emit(name, "V2", 0, sample, value, "ns")


def dialogue(version, messages):
    client, server = peers(version)
    with tcp_pair() as (left, right), ThreadPoolExecutor(max_workers=1) as worker:
        def echo():
            sizes = []
            for _ in messages:
                recovered = server.receive(right)
                body = server.encode(server.seal(recovered))
                transport.send_frame(right, body)
                sizes.append(len(body) + 4)
            return sizes

        remote = worker.submit(echo)
        rows = []
        for text in messages:
            start = perf_counter_ns()
            body = client.encode(client.seal(text))
            transport.send_frame(left, body)
            reply = client.receive(left)
            elapsed = perf_counter_ns() - start
            if reply.encode("utf-8") != text.encode("utf-8"):
                raise RuntimeError("TCP round trip altered data.")
            rows.append((elapsed, len(body) + 4))
        return [(ns, n + response) for (ns, n), response in zip(rows, remote.result(timeout=10), strict=True)]


def tcp(emit):
    for index, size in enumerate(SIZES):
        for version in ordered(index):
            rows = dialogue(version, ("x" * size,) * 110)[10:]
            for sample, (ns, length) in enumerate(rows):
                emit("tcp_rtt", version, size, sample, ns, "ns")
                emit("tcp_wire", version, size, sample, length, "B")
                emit("tcp_overhead", version, size, sample, length - 2 * size, "B")
                emit("tcp_goodput", version, size, sample, 2 * size * 1e9 / (2**20 * ns), "MiB/s")


def run(target, runtime, section="all"):
    with target.open("x", encoding="utf-8", newline="") as file:
        writer = csv_writer(file, COLUMNS)

        def emit(metric, version, size, sample, value, unit):
            writer.writerow(dict(zip(COLUMNS, (metric, version, size, sample, value, unit), strict=True)))

        if section in ("all", "micro"):
            micro(emit)
        file.flush()
        if section == "all":
            with contextlib.redirect_stdout(io.StringIO()):
                setup(emit, runtime)
        file.flush()
        if section in ("all", "tcp"):
            tcp(emit)
        file.flush()
        if section == "all":
            for sample in range(2):
                for version in ordered(sample):
                    (evidence, ok), duration = timed(lambda: run_demo(runtime / "processes", runtime / "demo_evidence", version.lower()))
                    if not ok:
                        raise RuntimeError(f"Demo validation failed: {evidence.name}")
                    emit("process_total", version, 0, sample, duration, "ns")
