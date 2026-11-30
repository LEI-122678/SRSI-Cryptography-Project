import pytest

from common.errors import ProtocolError
from common.protocol import decode_binary, decode_message, encode_binary, encode_message


def test_round_trip_of_message_and_binary() -> None:
    value = encode_message("REGISTER_REQUEST", {"agent_id": "Agent1", "csr": encode_binary(b"\x00\xff")})
    decoded = decode_message(value)
    assert decoded.kind == "REGISTER_REQUEST"
    assert decoded.fields["agent_id"] == "Agent1"
    assert decode_binary(decoded.fields["csr"], 2) == b"\x00\xff"


@pytest.mark.parametrize(
    "payload",
    [
        b"{broken",
        b"\xff",
        b"[]",
        b'{"type":"DISCONNECT","version":2}',
        b'{"type":"DISCONNECT","version":true}',
        b'{"type":"ERROR","version":1,"code":"request_rejected","extra":1}',
        b'{"type":"REGISTER_REQUEST","version":1,"agent_id":"Agent1","csr":12}',
        b'{"type":"REGISTER_REQUEST","version":1,"agent_id":"Agent1","agent_id":"Agent2","csr":"dA=="}',
        b'{"type":"DISCONNECT","version":1,"session":"invalid"}',
    ],
    ids=["json", "utf8", "array", "version", "boolean", "extra", "field-type", "duplicate", "session"],
)
def test_rejects_malformed_frames(payload: bytes) -> None:
    with pytest.raises(ProtocolError):
        decode_message(payload)


@pytest.mark.parametrize("value", ["$===", "a", "Zg= =", "Zh==", "ç"], ids=["characters", "length", "space", "canonical", "nonascii"])
def test_invalid_base64(value: str) -> None:
    with pytest.raises(ProtocolError):
        decode_binary(value, 16)


def test_binary_size_limit() -> None:
    with pytest.raises(ProtocolError):
        decode_binary(encode_binary(b"abc"), 2)
