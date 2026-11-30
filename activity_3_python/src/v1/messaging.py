import hashlib
from socket import socket

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from common import transport
from common.cli import event
from common.errors import ProtocolError
from common.protocol import MAX_TEXT, decode_binary, encode_binary
from v1.session import Session

BLOCK_BYTES = 16
DEMO_MESSAGES = (
    ("Agent2", "Olá, Agent1! Comunicação iniciada."),
    ("Agent1", "Resposta recebida com êxito."),
    ("Agent2", ""),
    ("Agent1", "  João: ação, água e coração.\r\nSegunda linha. "),
    ("Agent2", "0123456789ABCDEF"),
    ("Agent1", "Mensagem longa com pontuação e acentos. " * 24),
)


def encrypt_text(key: bytes, text: str) -> bytes:
    try:
        raw = text.encode("utf-8")
    except UnicodeError as error:
        raise ProtocolError("Text cannot be encoded as UTF-8.") from error
    if len(key) != BLOCK_BYTES or len(raw) > MAX_TEXT:
        raise ProtocolError("Invalid AES-128 key size or application message length.")
    pad = padding.PKCS7(BLOCK_BYTES * 8).padder()
    encryptor = Cipher(algorithms.AES128(key), modes.ECB()).encryptor()
    return encryptor.update(pad.update(raw) + pad.finalize()) + encryptor.finalize()


def decrypt_text(key: bytes, ciphertext: bytes) -> str:
    if len(key) != BLOCK_BYTES or not 1 <= len(ciphertext) <= MAX_TEXT + BLOCK_BYTES or len(ciphertext) % BLOCK_BYTES:
        raise ProtocolError("Invalid encrypted message.")
    try:
        decryptor = Cipher(algorithms.AES128(key), modes.ECB()).decryptor()
        unpad = padding.PKCS7(BLOCK_BYTES * 8).unpadder()
        plaintext = unpad.update(decryptor.update(ciphertext) + decryptor.finalize()) + unpad.finalize()
        if len(plaintext) > MAX_TEXT:
            raise ValueError
        return plaintext.decode("utf-8")
    except ValueError as error:
        raise ProtocolError("Invalid encrypted message.") from error


def _application_event(role: str, operation: str, session: Session, text: str, ciphertext: bytes, demo: bool) -> None:
    raw = text.encode("utf-8")
    details = {
        "sha256": hashlib.sha256(raw).hexdigest(),
        "wire_sha256": hashlib.sha256(ciphertext).hexdigest(),
    } if demo else {}
    event(role, operation, kind="ENCRYPTED_MESSAGE", session=session.identifier, size=len(raw), **details)


def _send_text(connection: socket, role: str, session: Session, text: str, demo: bool) -> None:
    ciphertext = encrypt_text(session.key, text)
    transport.send(connection, "ENCRYPTED_MESSAGE", session=session.identifier, ciphertext=encode_binary(ciphertext))
    _application_event(role, "message_sent", session, text, ciphertext, demo)


def _receive_text(connection: socket, role: str, session: Session, demo: bool) -> str | None:
    frame = transport.expect(connection, "ENCRYPTED_MESSAGE", "DISCONNECT", session=session.identifier)
    if frame.kind == "DISCONNECT":
        transport.send(connection, "DISCONNECT", session=session.identifier)
        event(role, "disconnect_acknowledged", kind="DISCONNECT", session=session.identifier)
        return None
    data = decode_binary(frame.fields["ciphertext"], MAX_TEXT + BLOCK_BYTES)
    text = decrypt_text(session.key, data)
    _application_event(role, "message_recovered", session, text, data, demo)
    return text


def _disconnect(connection: socket, role: str, session: Session) -> None:
    transport.send(connection, "DISCONNECT", session=session.identifier)
    transport.expect(connection, "DISCONNECT", session=session.identifier)
    event(role, "disconnect_completed", kind="DISCONNECT", session=session.identifier)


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
            raise ProtocolError("Expected the demo disconnect.")
        return

    send_next = role == "Agent2"
    while True:
        if send_next:
            try:
                text = input(f"{role} > ")
            except EOFError:
                text = "/quit"
            if text == "/quit":
                _disconnect(connection, role, session)
                return
            _send_text(connection, role, session, text, demo=False)
        else:
            received = _receive_text(connection, role, session, demo=False)
            if received is None:
                return
            print(f"Peer: {received!r}", flush=True)
        send_next = not send_next
