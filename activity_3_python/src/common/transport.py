import ipaddress
import socket
import struct
import time

from common.errors import ProtocolError, TransportError
from common.protocol import MAX_FRAME, Message, decode_message, encode_message

DEFAULT_HOST = "127.0.0.1"
DEFAULT_TIMEOUT = 30.0
PREFIX = struct.Struct("!I")
Endpoint = tuple[str, int]


def loopback_address(value: str) -> str:
    address = ipaddress.IPv4Address(value)
    if not address.is_loopback:
        raise ValueError("Only IPv4 loopback addresses are accepted.")
    return str(address)


def open_listener(endpoint: Endpoint) -> socket.socket:
    host, port = endpoint
    return socket.create_server((loopback_address(host), port), family=socket.AF_INET, backlog=8)


def open_connection(endpoint: Endpoint, timeout: float, source_port: int = 0) -> socket.socket:
    host, port = endpoint
    address = loopback_address(host)
    source = (DEFAULT_HOST, source_port) if source_port else None
    return socket.create_connection((address, port), timeout=timeout, source_address=source)


def _read_exact(
    connection: socket.socket, length: int, deadline: float, *, allow_eof: bool = False
) -> bytes | None:
    data = bytearray()
    while len(data) < length:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TransportError("TCP frame timed out.")
        connection.settimeout(remaining)
        received = connection.recv(length - len(data))
        if not received:
            if allow_eof and not data:
                return None
            raise TransportError("Connection closed inside a TCP frame.")
        data.extend(received)
    return bytes(data)


def receive_frame(connection: socket.socket) -> bytes | None:
    timeout = connection.gettimeout()
    deadline = time.monotonic() + (timeout if timeout is not None else DEFAULT_TIMEOUT)
    try:
        header = _read_exact(connection, PREFIX.size, deadline, allow_eof=True)
        if header is None:
            return None
        (length,) = PREFIX.unpack(header)
        if not 1 <= length <= MAX_FRAME:
            raise ProtocolError("Invalid TCP frame length.")
        return _read_exact(connection, length, deadline)
    except TimeoutError as error:
        raise TransportError("TCP frame timed out.") from error
    except OSError as error:
        raise TransportError("TCP receive failed.") from error
    finally:
        connection.settimeout(timeout)


def receive(connection: socket.socket) -> Message | None:
    payload = receive_frame(connection)
    return decode_message(payload) if payload is not None else None


def send_frame(connection: socket.socket, payload: bytes) -> None:
    if not 1 <= len(payload) <= MAX_FRAME:
        raise ProtocolError("TCP frame exceeds the size limit.")
    try:
        connection.sendall(PREFIX.pack(len(payload)) + payload)
    except OSError as error:
        raise TransportError("TCP send did not complete.") from error


def send(connection: socket.socket, kind: str, **fields: str) -> None:
    send_frame(connection, encode_message(kind, fields))


def expect(connection: socket.socket, *kinds: str, session: str | None = None) -> Message:
    message = receive(connection)
    if message is None:
        raise TransportError("Connection closed before the expected message.")
    if message.kind not in kinds or (session is not None and message.fields.get("session") != session):
        raise ProtocolError("Unexpected message in the current state.")
    return message
