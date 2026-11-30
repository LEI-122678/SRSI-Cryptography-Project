import secrets
import socket
from concurrent.futures import ThreadPoolExecutor

import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from common.errors import ProtocolError
from common.protocol import MAX_TEXT, decode_binary, encode_binary
from common import transport
from v2 import messaging, protocol
from v2.key_schedule import derive
from v2.session import RECORD_LIMIT, Session, associated_data, nonce_for

SID = "a" * 32


def pair() -> tuple[Session, Session]:
    schedule = derive(secrets.token_bytes(32), b"fixture")
    return Session.established(SID, "Agent1", schedule), Session.established(SID, "Agent2", schedule)


@pytest.mark.parametrize("text", ["", "x", "Olá, João!", "a" * MAX_TEXT], ids=["empty", "short", "utf8", "maximum"])
def test_gcm_both_directions(text: str) -> None:
    client, server = pair()
    for sender, receiver in ((client, server), (server, client)):
        fields = sender.outbound.seal("ENCRYPTED_MESSAGE", text)
        result, size = receiver.inbound.open(protocol.Message("ENCRYPTED_MESSAGE", fields))
        assert result == text and size == len(text.encode("utf-8"))
        assert sender.outbound.sequence == receiver.inbound.sequence == 1


def test_nonce_construction_and_bound() -> None:
    base = bytes.fromhex("0123456789abcdefabcdef10")
    assert nonce_for(base, 0) == base
    assert nonce_for(base, 1).hex() == "0123456789abcdefabcdef11"
    assert len({nonce_for(base, n) for n in (0, 1, 2, RECORD_LIMIT - 1)}) == 4
    with pytest.raises(ProtocolError):
        nonce_for(base, RECORD_LIMIT)


@pytest.mark.parametrize("change", ["ciphertext", "tag", "aad", "sequence", "session", "direction"])
def test_negative_record_does_not_advance_counter(change: str) -> None:
    client, server = pair()
    fields = client.outbound.seal("ENCRYPTED_MESSAGE", "Mensagem")
    altered = fields.copy()
    kind = "ENCRYPTED_MESSAGE"
    if change in {"ciphertext", "tag"}:
        data = bytearray(decode_binary(str(altered["ciphertext"]), 128))
        data[0 if change == "ciphertext" else -1] ^= 1
        altered["ciphertext"] = encode_binary(bytes(data))
    elif change == "aad":
        kind = "CLOSE"
    elif change == "sequence":
        altered["sequence"] = 1
    elif change == "session":
        altered["session"] = "b" * 32
    else:
        altered["source"], altered["destination"] = altered["destination"], altered["source"]
    with pytest.raises(ProtocolError, match="rejected"):
        server.inbound.open(protocol.Message(kind, altered))
    assert server.inbound.sequence == 0
    assert server.inbound.open(protocol.Message("ENCRYPTED_MESSAGE", fields))[0] == "Mensagem"


def test_aad_is_canonical_and_contains_context() -> None:
    assert associated_data(SID, "Agent1", "Agent2", "CLOSE", 9) == protocol.canonical({
        "version": 2, "session": SID, "source": "Agent1", "destination": "Agent2", "type": "CLOSE", "sequence": 9,
    })
    key = bytes(16)
    data = AESGCM(key).encrypt(bytes(12), b"", b"aad")
    assert len(data) == 16


def test_negative_repeated_record() -> None:
    client, server = pair()
    frame = protocol.Message("ENCRYPTED_MESSAGE", client.outbound.seal("ENCRYPTED_MESSAGE", "X"))
    server.inbound.open(frame)
    with pytest.raises(ProtocolError, match="rejected"):
        server.inbound.open(frame)
    assert server.inbound.sequence == 1


def test_negative_tampered_close_and_genuine_acknowledgement() -> None:
    client, server = pair()
    close = client.outbound.seal("CLOSE")
    with pytest.raises(ProtocolError):
        server.inbound.open(protocol.Message("CLOSE_ACK", close))
    assert server.inbound.sequence == 0
    assert server.inbound.open(protocol.Message("CLOSE", close))[0] == ""
    ack = server.outbound.seal("CLOSE_ACK")
    assert client.inbound.open(protocol.Message("CLOSE_ACK", ack))[0] == ""


def test_counter_limit_reserves_close_and_prevents_overflow() -> None:
    client, server = pair()
    client.outbound.sequence = server.inbound.sequence = RECORD_LIMIT - 1
    with pytest.raises(ProtocolError):
        client.outbound.seal("ENCRYPTED_MESSAGE", "overflow")
    close = client.outbound.seal("CLOSE")
    assert server.inbound.open(protocol.Message("CLOSE", close)) == ("", 0)
    assert client.outbound.sequence == server.inbound.sequence == RECORD_LIMIT
    with pytest.raises(ProtocolError):
        client.outbound.seal("CLOSE")


def test_interactive_counter_limit_performs_authenticated_close() -> None:
    client, server = pair()
    server.outbound.sequence = client.inbound.sequence = RECORD_LIMIT - 1
    left, right = socket.socketpair()
    with left, right, ThreadPoolExecutor(max_workers=2) as pool:
        left.settimeout(2)
        right.settimeout(2)
        execute_client = pool.submit(messaging.run_dialog, left, "Agent1", client)
        execute_server = pool.submit(messaging.run_dialog, right, "Agent2", server)
        execute_client.result(timeout=3)
        execute_server.result(timeout=3)
    assert server.outbound.sequence == client.inbound.sequence == RECORD_LIMIT
    assert client.outbound.sequence == server.inbound.sequence == 1


def test_negative_v1_receiver_rejects_v2_frame() -> None:
    left, right = socket.socketpair()
    with left, right:
        protocol.send(left, "REGISTER_REQUEST", agent_id="Agent1", csr="AA==")
        with pytest.raises(ProtocolError, match="version"):
            transport.expect(right, "REGISTER_REQUEST")


def test_negative_unexpected_state_on_wire() -> None:
    left, right = socket.socketpair()
    with left, right:
        protocol.send(left, "CLOSE", session=SID, source="Agent1", destination="Agent2", sequence=0, ciphertext="AA==")
        with pytest.raises(ProtocolError, match="V2 state"):
            protocol.expect(right, "CLIENT_AUTH", session=SID)


@pytest.mark.parametrize("sequence", [True, "0", 1.0])
def test_negative_noninteger_sequence(sequence: object) -> None:
    payload = protocol.canonical({
        "version": 2, "type": "CLOSE", "session": SID, "source": "Agent1", "destination": "Agent2",
        "sequence": sequence, "ciphertext": "AA==",
    })
    with pytest.raises(ProtocolError):
        protocol.decode(payload)
