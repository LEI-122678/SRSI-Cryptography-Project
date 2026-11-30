from hashlib import sha256
from socket import socket

from common.cli import event
from common.errors import ProtocolError
from common.protocol import MAX_TEXT, decode_binary
from v1.messaging import DEMO_MESSAGES
from v2 import protocol as wire
from v2.session import RECORD_LIMIT, TAG_BYTES, Session


def _record_event(
    role: str, operation: str, session: Session, kind: str, text: str, ciphertext: str, sequence: int, demo: bool,
) -> None:
    raw = text.encode("utf-8")
    details = {
        "sha256": sha256(raw).hexdigest(),
        "wire_sha256": sha256(decode_binary(ciphertext, MAX_TEXT + TAG_BYTES)).hexdigest(),
    } if demo else {}
    event(role, operation, kind=kind, session=session.identifier, sequence=sequence, size=len(raw), **details)


def _send_text(connection: socket, role: str, session: Session, text: str, demo: bool) -> None:
    fields = session.outbound.seal("ENCRYPTED_MESSAGE", text)
    wire.send(connection, "ENCRYPTED_MESSAGE", **fields)
    _record_event(role, "message_sent", session, "ENCRYPTED_MESSAGE", text,
                  str(fields["ciphertext"]), int(fields["sequence"]), demo)


def _receive_text(connection: socket, role: str, session: Session, demo: bool) -> str | None:
    frame = wire.expect(connection, "ENCRYPTED_MESSAGE", "CLOSE", session=session.identifier)
    text, _ = session.inbound.open(frame)
    if frame.kind == "CLOSE":
        wire.send(connection, "CLOSE_ACK", **session.outbound.seal("CLOSE_ACK"))
        event(role, "disconnect_acknowledged", kind="CLOSE_ACK", session=session.identifier)
        return None
    _record_event(role, "message_recovered", session, frame.kind, text, frame.text("ciphertext"),
                  int(frame.fields["sequence"]), demo)
    return text


def _disconnect(connection: socket, role: str, session: Session) -> None:
    wire.send(connection, "CLOSE", **session.outbound.seal("CLOSE"))
    confirmation = wire.expect(connection, "CLOSE_ACK", session=session.identifier)
    session.inbound.open(confirmation)
    event(role, "disconnect_completed", kind="CLOSE_ACK", session=session.identifier)


def run_dialog(connection: socket, role: str, session: Session, *, demo: bool = False) -> None:
    if demo:
        for sender, expected in DEMO_MESSAGES:
            if sender == role:
                _send_text(connection, role, session, expected, demo=True)
            elif _receive_text(connection, role, session, demo=True) != expected:
                raise ProtocolError("Demo message differed from the expected fixture.")
        if role == "Agent1":
            _disconnect(connection, role, session)
        elif _receive_text(connection, role, session, demo=True) is not None:
            raise ProtocolError("Expected an authenticated close.")
        return

    send_turn = role == "Agent2"
    while True:
        if send_turn:
            if session.outbound.sequence == RECORD_LIMIT - 1:
                _disconnect(connection, role, session)
                return
            try:
                text = input(f"{role} > ")
            except EOFError:
                text = "/quit"
            if text == "/quit":
                _disconnect(connection, role, session)
                return
            _send_text(connection, role, session, text, demo=False)
        else:
            text = _receive_text(connection, role, session, demo=False)
            if text is None:
                return
            print(f"Peer: {text!r}", flush=True)
        send_turn = not send_turn
