import secrets
from socket import socket

from cryptography import x509
from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import Encoding

from common import certificates
from common.cli import event
from common.errors import LabError, SessionKeyError
from common.protocol import MAX_DOCUMENT, decode_binary, encode_binary
from v2 import authentication as auth
from v2 import key_schedule, protocol as wire
from v2.session import Session


def _binary(frame: wire.Message, name: str, size: int) -> bytes:
    value = decode_binary(frame.text(name), size)
    if len(value) != size:
        raise SessionKeyError("V2 negotiation rejected.")
    return value


def _fingerprint(cert: x509.Certificate) -> str:
    return cert.fingerprint(hashes.SHA256()).hex()


def _send_hello(connection: socket, kind: str, identifier: str, cert: x509.Certificate, challenge: bytes) -> None:
    wire.send(connection, kind, session=identifier, suite=wire.SUITE,
              certificate=encode_binary(cert.public_bytes(Encoding.DER)), challenge=encode_binary(challenge))


def _peer_hello(
    frame: wire.Message, trusted: x509.Certificate, peer: str, role: str,
) -> tuple[x509.Certificate, rsa.RSAPublicKey, bytes]:
    cert = x509.load_der_x509_certificate(decode_binary(frame.text("certificate"), MAX_DOCUMENT))
    key = certificates.validate_agent(cert, trusted, peer)
    challenge = _binary(frame, "challenge", 32)
    event(role, "peer_certificate_validated", kind=frame.kind, session=frame.text("session"), peer=peer,
          **certificates.public_details(cert))
    return cert, key, challenge


def _client(connection: socket, own: x509.Certificate, root: x509.Certificate, private: rsa.RSAPrivateKey) -> Session:
    role = "Agent1"
    identifier = secrets.token_hex(16)
    challenge = secrets.token_bytes(32)
    _send_hello(connection, "CLIENT_HELLO", identifier, own, challenge)
    reply = wire.expect(connection, "SERVER_HELLO", session=identifier)
    peer, public, peer_challenge = _peer_hello(reply, root, "Agent2", role)
    hello = auth.hello_transcript(identifier, _fingerprint(own), _fingerprint(peer), challenge, peer_challenge)

    master = secrets.token_bytes(auth.MASTER_BYTES)
    envelope = auth.wrap_master(public, hello, master)
    transcript = auth.auth_transcript(hello, envelope)
    signature = auth.sign(private, role, transcript)
    wire.send(connection, "CLIENT_AUTH", session=identifier, envelope=encode_binary(envelope), signature=encode_binary(signature))
    event(role, "session_key_sent", kind="CLIENT_AUTH", session=identifier, envelope_bytes=len(envelope))

    peer_auth = wire.expect(connection, "SERVER_AUTH", session=identifier)
    peer_signature = _binary(peer_auth, "signature", auth.RSA_BYTES)
    auth.verify(public, "Agent2", transcript, peer_signature)
    event(role, "peer_authenticated", kind="SERVER_AUTH", session=identifier, peer="Agent2")
    finished = auth.finished_transcript(transcript, signature, peer_signature)
    schedule = key_schedule.derive(master, finished)
    wire.send(connection, "CLIENT_FINISH", session=identifier,
              confirmation=encode_binary(auth.confirm(schedule.client.confirmation, role, finished)))
    acknowledgement = wire.expect(connection, "SERVER_FINISH", session=identifier)
    auth.verify_confirmation(schedule.server.confirmation, "Agent2", finished, _binary(acknowledgement, "confirmation", 32))
    event(role, "session_confirmed", kind="SERVER_FINISH", session=identifier)
    return Session.established(identifier, role, schedule)


def _server(connection: socket, own: x509.Certificate, root: x509.Certificate, private: rsa.RSAPrivateKey) -> Session:
    role = "Agent2"
    request = wire.expect(connection, "CLIENT_HELLO")
    identifier = request.text("session")
    peer, public, peer_challenge = _peer_hello(request, root, "Agent1", role)
    challenge = secrets.token_bytes(32)
    _send_hello(connection, "SERVER_HELLO", identifier, own, challenge)
    hello = auth.hello_transcript(identifier, _fingerprint(peer), _fingerprint(own), peer_challenge, challenge)

    peer_auth = wire.expect(connection, "CLIENT_AUTH", session=identifier)
    envelope = _binary(peer_auth, "envelope", auth.RSA_BYTES)
    peer_signature = _binary(peer_auth, "signature", auth.RSA_BYTES)
    transcript = auth.auth_transcript(hello, envelope)
    auth.verify(public, "Agent1", transcript, peer_signature)
    event(role, "peer_authenticated", kind="CLIENT_AUTH", session=identifier, peer="Agent1")
    master = auth.unwrap_master(private, hello, envelope)
    event(role, "session_key_recovered", kind="CLIENT_AUTH", session=identifier, envelope_bytes=len(envelope))

    signature = auth.sign(private, role, transcript)
    wire.send(connection, "SERVER_AUTH", session=identifier, signature=encode_binary(signature))
    finished = auth.finished_transcript(transcript, peer_signature, signature)
    schedule = key_schedule.derive(master, finished)
    acknowledgement = wire.expect(connection, "CLIENT_FINISH", session=identifier)
    auth.verify_confirmation(schedule.client.confirmation, "Agent1", finished, _binary(acknowledgement, "confirmation", 32))
    wire.send(connection, "SERVER_FINISH", session=identifier,
              confirmation=encode_binary(auth.confirm(schedule.server.confirmation, role, finished)))
    event(role, "session_confirmed", kind="CLIENT_FINISH", session=identifier)
    return Session.established(identifier, role, schedule)


def negotiate(
    connection: socket, role: str, own: x509.Certificate, root: x509.Certificate, private: rsa.RSAPrivateKey,
) -> Session:
    try:
        return (_client if role == "Agent1" else _server)(connection, own, root, private)
    except (LabError, ValueError, UnsupportedAlgorithm) as error:
        raise SessionKeyError("V2 negotiation rejected.") from error
