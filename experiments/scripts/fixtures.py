"""Campaign-only fixtures built on unchanged SRSI modules."""
import csv
import secrets
import socket
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "activity_3_python/src"))

from common import certificates, protocol, transport
from common.crypto_utils import generate_key
from common.protocol import decode_binary, encode_binary
from v1 import messaging as legacy
from v2 import protocol as secure
from v2.key_schedule import derive
from v2.session import Session

SIZES = (16, 64, 256, 1024, 4096, 16384, 32768)
VERSIONS = ("V1", "V2")
CASES = ("", "Olá", "x" * 32768, "ação, João, água", "linha 1\r\nlinha 2", "repetida", "repetida")


def csv_writer(file, columns):
    writer = csv.DictWriter(file, fieldnames=columns)
    writer.writeheader()
    return writer


@contextmanager
def tcp_pair():
    with transport.open_listener(("127.0.0.1", 0)) as listener:
        with transport.open_connection(listener.getsockname(), 8) as client:
            server, _ = listener.accept()
            with server:
                server.settimeout(8)
                yield client, server


def pki():
    ca = generate_key()
    root = certificates.create_root(ca)
    keys = [generate_key(), generate_key()]
    leaves = [certificates.issue_agent(f"Agent{i}", key.public_key(), root, ca) for i, key in enumerate(keys, 1)]
    return ca, root, keys, leaves


@dataclass(repr=False)
class Peer:
    version: str
    sid: str
    state: bytes | Session

    def seal(self, text: str):
        if self.version == "V1":
            return {"session": self.sid, "ciphertext": encode_binary(legacy.encrypt_text(self.state, text))}
        return self.state.outbound.seal("ENCRYPTED_MESSAGE", text)

    def open(self, fields):
        if fields["session"] != self.sid:
            raise protocol.ProtocolError("Unexpected session.")
        if self.version == "V1":
            return legacy.decrypt_text(self.state, decode_binary(fields["ciphertext"], protocol.MAX_TEXT + 16))
        return self.state.inbound.open(secure.Message("ENCRYPTED_MESSAGE", fields))[0]

    def encode(self, fields):
        if self.version == "V1":
            return protocol.encode_message("ENCRYPTED_MESSAGE", fields)
        return secure.canonical({"version": 2, "type": "ENCRYPTED_MESSAGE", **fields})

    def receive(self, connection: socket.socket):
        wire = transport if self.version == "V1" else secure
        return self.open(wire.expect(connection, "ENCRYPTED_MESSAGE", session=self.sid).fields)


def peers(version: str):
    sid = secrets.token_hex(16)
    if version == "V1":
        material = secrets.token_bytes(16)
        return Peer(version, sid, material), Peer(version, sid, material)
    material = derive(secrets.token_bytes(32), secrets.token_bytes(64))
    return tuple(Peer(version, sid, Session.established(sid, role, material)) for role in ("Agent1", "Agent2"))
