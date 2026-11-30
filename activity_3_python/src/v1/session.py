import re
import secrets
import uuid
from dataclasses import dataclass, field
from socket import socket

from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.serialization import Encoding

from common import certificates, transport
from common.cli import event
from common.errors import ProtocolError, SessionKeyError
from common.protocol import MAX_DOCUMENT, decode_binary, encode_binary

SESSION_BYTES = 16
RSA_ENVELOPE_BYTES = 256
HEX_KEY = re.compile(rb"[0-9a-f]{32}")


@dataclass(frozen=True)
class Session:
    identifier: str
    key: bytes = field(repr=False)


def generate_session_key() -> bytes:
    return secrets.token_bytes(SESSION_BYTES)


def wrap_key(key: bytes, public_key: rsa.RSAPublicKey) -> bytes:
    if len(key) != SESSION_BYTES:
        raise SessionKeyError("Session establishment failed.")
    return public_key.encrypt(key.hex().encode("ascii"), padding.PKCS1v15())


def unwrap_key(envelope: bytes, private_key: rsa.RSAPrivateKey) -> bytes:
    try:
        if len(envelope) != RSA_ENVELOPE_BYTES:
            raise ValueError
        plaintext = private_key.decrypt(envelope, padding.PKCS1v15())
        if HEX_KEY.fullmatch(plaintext) is None:
            raise ValueError
        return bytes.fromhex(plaintext.decode("ascii"))
    except ValueError as error:
        raise SessionKeyError("Session establishment failed.") from error


def _send_certificate(connection: socket, role: str, identifier: str, cert: x509.Certificate) -> None:
    transport.send(connection, "CERTIFICATE_EXCHANGE", session=identifier, certificate=encode_binary(cert.public_bytes(Encoding.DER)))
    event(role, "certificate_sent", kind="CERTIFICATE_EXCHANGE", session=identifier)


def _accept_certificate(role: str, peer: str, identifier: str, encoded: str, root: x509.Certificate) -> rsa.RSAPublicKey:
    cert = x509.load_der_x509_certificate(decode_binary(encoded, MAX_DOCUMENT))
    key = certificates.validate_agent(cert, root, peer)
    event(role, "peer_certificate_validated", kind="CERTIFICATE_EXCHANGE", session=identifier, peer=peer,
          **certificates.public_details(cert))
    return key


def initiate(connection: socket, own: x509.Certificate, root: x509.Certificate) -> Session:
    role = "Agent1"
    identifier = uuid.uuid4().hex
    _send_certificate(connection, role, identifier, own)
    response = transport.expect(connection, "CERTIFICATE_EXCHANGE", session=identifier)
    public_key = _accept_certificate(role, "Agent2", identifier, response.fields["certificate"], root)
    key = generate_session_key()
    envelope = wrap_key(key, public_key)
    transport.send(connection, "SESSION_KEY", session=identifier, ciphertext=encode_binary(envelope))
    event(role, "session_key_sent", kind="SESSION_KEY", session=identifier, envelope_bytes=len(envelope))
    return Session(identifier, key)


def respond(connection: socket, own: x509.Certificate, root: x509.Certificate, key: rsa.RSAPrivateKey) -> Session:
    role = "Agent2"
    request = transport.expect(connection, "CERTIFICATE_EXCHANGE")
    identifier = request.fields["session"]
    _send_certificate(connection, role, identifier, own)
    _accept_certificate(role, "Agent1", identifier, request.fields["certificate"], root)
    frame = transport.expect(connection, "SESSION_KEY", session=identifier)
    try:
        envelope = decode_binary(frame.fields["ciphertext"], RSA_ENVELOPE_BYTES)
        recovered = unwrap_key(envelope, key)
    except ProtocolError as error:
        raise SessionKeyError("Session establishment failed.") from error
    event(role, "session_key_recovered", kind="SESSION_KEY", session=identifier, envelope_bytes=len(envelope))
    return Session(identifier, recovered)
