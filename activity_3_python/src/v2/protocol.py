import json
from dataclasses import dataclass
from socket import socket

from common import transport
from common.errors import ProtocolError, TransportError
from common.protocol import SESSION_ID, decode_json

VERSION = 2
SUITE = "RSA2048-PSS-SHA256-OAEP-SHA256-HKDF-SHA256-AES128-GCM"
HELLO_FIELDS = {"session", "suite", "certificate", "challenge"}
RECORD_FIELDS = {"session", "source", "destination", "sequence", "ciphertext"}
RECORD_TYPES = frozenset({"ENCRYPTED_MESSAGE", "CLOSE", "CLOSE_ACK"})
SCHEMAS = {
    "REGISTER_REQUEST": {"agent_id", "csr"},
    "REGISTER_RESPONSE": {"agent_id", "certificate", "root"},
    "ERROR": {"code"},
    "CLIENT_HELLO": HELLO_FIELDS,
    "SERVER_HELLO": HELLO_FIELDS,
    "CLIENT_AUTH": {"session", "envelope", "signature"},
    "SERVER_AUTH": {"session", "signature"},
    "CLIENT_FINISH": {"session", "confirmation"},
    "SERVER_FINISH": {"session", "confirmation"},
    **{kind: RECORD_FIELDS for kind in RECORD_TYPES},
}


@dataclass(frozen=True)
class Message:
    kind: str
    fields: dict[str, str | int]

    def text(self, name: str) -> str:
        value = self.fields[name]
        if not isinstance(value, str):
            raise ProtocolError("Unexpected string field.")
        return value


def canonical(value: dict[str, object]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")


def decode(payload: bytes) -> Message:
    value = decode_json(payload)
    if not isinstance(value, dict) or type(value.get("version")) is not int or value["version"] != VERSION:
        raise ProtocolError("Incompatible protocol version.")
    kind = value.get("type")
    if not isinstance(kind, str) or kind not in SCHEMAS:
        raise ProtocolError("Unexpected V2 message type.")
    fields = {key: item for key, item in value.items() if key not in ("type", "version")}
    if fields.keys() != SCHEMAS[kind] or any(
        type(item) is not (int if key == "sequence" else str) for key, item in fields.items()
    ):
        raise ProtocolError("Unexpected V2 message fields.")
    if "session" in fields and not SESSION_ID.fullmatch(fields["session"]):
        raise ProtocolError("Invalid V2 session identifier.")
    if ("suite" in fields and fields["suite"] != SUITE) or (kind == "ERROR" and fields["code"] != "request_rejected"):
        raise ProtocolError("Unexpected V2 control value.")
    if "agent_id" in fields and not 1 <= len(fields["agent_id"]) <= 32:
        raise ProtocolError("Invalid V2 agent identifier.")
    return Message(kind, fields)


def send(connection: socket, kind: str, **fields: str | int) -> None:
    payload = canonical({"version": VERSION, "type": kind, **fields})
    decode(payload)
    transport.send_frame(connection, payload)


def expect(connection: socket, *kinds: str, session: str | None = None) -> Message:
    payload = transport.receive_frame(connection)
    if payload is None:
        raise TransportError("Connection ended before the expected V2 message.")
    frame = decode(payload)
    if frame.kind not in kinds or (session is not None and frame.fields.get("session") != session):
        raise ProtocolError("Unexpected message in the V2 state.")
    return frame
