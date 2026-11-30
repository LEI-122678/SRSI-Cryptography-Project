import socket
import threading
import time

import pytest

from common.errors import ProtocolError, TransportError
from common.protocol import MAX_FRAME, encode_message
from common.transport import PREFIX, expect, open_listener, receive, send

SESSION = "a" * 32


def _frame(kind: str, **fields: str) -> bytes:
    payload = encode_message(kind, fields)
    return PREFIX.pack(len(payload)) + payload


def test_fragmented_frame() -> None:
    with socket.create_server(("127.0.0.1", 0)) as listener:
        with socket.create_connection(listener.getsockname(), timeout=2) as sender:
            receiver, _ = listener.accept()
            with receiver:
                receiver.settimeout(2)
                data = _frame("DISCONNECT", session=SESSION)

                def write_fragments() -> None:
                    for part in (data[:2], data[2:8], data[8:]):
                        sender.sendall(part)
                        time.sleep(0.03)

                writer = threading.Thread(target=write_fragments)
                writer.start()
                try:
                    assert expect(receiver, "DISCONNECT", session=SESSION).kind == "DISCONNECT"
                finally:
                    writer.join(timeout=2)


def test_two_frames_in_one_write() -> None:
    left, right = socket.socketpair()
    with left, right:
        left.sendall(_frame("ERROR", code="request_rejected") + _frame("DISCONNECT", session=SESSION))
        assert expect(right, "ERROR").kind == "ERROR"
        assert expect(right, "DISCONNECT", session=SESSION).kind == "DISCONNECT"


@pytest.mark.parametrize("length", [0, MAX_FRAME + 1])
def test_inbound_frame_size(length: int) -> None:
    left, right = socket.socketpair()
    with left, right:
        left.sendall(PREFIX.pack(length))
        with pytest.raises(ProtocolError, match="frame length"):
            receive(right)


def test_outbound_frame_size() -> None:
    left, right = socket.socketpair()
    with left, right, pytest.raises(ProtocolError, match="size limit"):
        send(left, "ENCRYPTED_MESSAGE", session=SESSION, ciphertext="a" * MAX_FRAME)


@pytest.mark.parametrize("partial", [b"\0", PREFIX.pack(20) + b"{}"], ids=["header", "body"])
def test_interrupted_frame(partial: bytes) -> None:
    left, right = socket.socketpair()
    with left, right:
        left.sendall(partial)
        left.shutdown(socket.SHUT_WR)
        with pytest.raises(TransportError, match="inside a TCP frame"):
            receive(right)


def test_read_timeout() -> None:
    left, right = socket.socketpair()
    with left, right:
        right.settimeout(0.05)
        left.sendall(b"\0")
        with pytest.raises(TransportError, match="timed out"):
            receive(right)
        assert right.gettimeout() == 0.05


def test_clean_eof_between_frames() -> None:
    left, right = socket.socketpair()
    with left, right:
        left.shutdown(socket.SHUT_WR)
        assert receive(right) is None


def test_unexpected_type_and_session() -> None:
    left, right = socket.socketpair()
    with left, right:
        send(left, "DISCONNECT", session=SESSION)
        with pytest.raises(ProtocolError, match="current state"):
            expect(right, "SESSION_KEY", session=SESSION)
        send(left, "DISCONNECT", session=SESSION)
        with pytest.raises(ProtocolError, match="current state"):
            expect(right, "DISCONNECT", session="b" * 32)


def test_rejects_external_bind() -> None:
    with pytest.raises(ValueError, match="loopback"):
        open_listener(("0.0.0.0", 0))
