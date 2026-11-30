import base64
import binascii
import json
import re
from dataclasses import dataclass

from common.errors import ProtocolError

VERSION = 1
MAX_FRAME = 64 * 1024
MAX_DOCUMENT = 4096
MAX_TEXT = 32 * 1024
SESSION_ID = re.compile(r"[0-9a-f]{32}")
SCHEMAS = {
    "REGISTER_REQUEST": {"agent_id", "csr"},
    "REGISTER_RESPONSE": {"agent_id", "certificate", "root"},
    "CERTIFICATE_EXCHANGE": {"session", "certificate"},
    "SESSION_KEY": {"session", "ciphertext"},
    "ENCRYPTED_MESSAGE": {"session", "ciphertext"},
    "ERROR": {"code"},
    "DISCONNECT": {"session"},
}


@dataclass(frozen=True)
class Message:
    kind: str
    fields: dict[str, str]


def encode_binary(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def decode_binary(value: str, maximum: int) -> bytes:
    if not value or len(value) > 4 * ((maximum + 2) // 3):
        raise ProtocolError("Invalid binary field length.")
    try:
        data = base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error) as error:
        raise ProtocolError("Invalid Base64 field.") from error
    if not data or len(data) > maximum or encode_binary(data) != value:
        raise ProtocolError("Invalid binary field encoding.")
    return data


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = {}
    for name, value in pairs:
        if name in result:
            raise ProtocolError("Duplicate JSON field.")
        result[name] = value
    return result


def _validate(message: object) -> Message:
    if not isinstance(message, dict):
        raise ProtocolError("Expected a JSON object.")
    version = message.get("version")
    kind = message.get("type")
    if type(version) is not int or version != VERSION or not isinstance(kind, str) or kind not in SCHEMAS:
        raise ProtocolError("Unexpected message type or version.")
    fields = {key: value for key, value in message.items() if key not in ("version", "type")}
    if fields.keys() != SCHEMAS[kind] or any(not isinstance(value, str) for value in fields.values()):
        raise ProtocolError("Unexpected message fields.")
    if "session" in fields and SESSION_ID.fullmatch(fields["session"]) is None:
        raise ProtocolError("Invalid session identifier.")
    if "agent_id" in fields and not 1 <= len(fields["agent_id"]) <= 32:
        raise ProtocolError("Invalid agent identifier.")
    if kind == "ERROR" and fields["code"] != "request_rejected":
        raise ProtocolError("Unexpected error code.")
    return Message(kind, fields)


def decode_json(payload: bytes) -> object:
    try:
        return json.loads(payload.decode("utf-8"), object_pairs_hook=_unique_object)
    except (ValueError, RecursionError) as error:
        raise ProtocolError("Malformed UTF-8 JSON.") from error


def decode_message(payload: bytes) -> Message:
    return _validate(decode_json(payload))


def encode_message(kind: str, fields: dict[str, str]) -> bytes:
    value = {"version": VERSION, "type": kind, **fields}
    _validate(value)
    return json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode("utf-8")
