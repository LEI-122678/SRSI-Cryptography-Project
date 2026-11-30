from hashlib import sha256

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, hmac
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from common.errors import SessionKeyError
from common.protocol import encode_binary
from v2.protocol import SUITE, VERSION, canonical

MASTER_BYTES = 32
RSA_BYTES = 256


def hello_transcript(
    session: str, client_certificate: str, server_certificate: str,
    client_challenge: bytes, server_challenge: bytes,
) -> bytes:
    return canonical({
        "version": VERSION, "session": session, "suite": SUITE,
        "initiator": "Agent1", "responder": "Agent2",
        "client_certificate": client_certificate, "server_certificate": server_certificate,
        "client_challenge": encode_binary(client_challenge), "server_challenge": encode_binary(server_challenge),
    })


def auth_transcript(hello: bytes, envelope: bytes) -> bytes:
    return canonical({"hello": encode_binary(hello), "envelope": encode_binary(envelope)})


def finished_transcript(transcript: bytes, client_signature: bytes, server_signature: bytes) -> bytes:
    return canonical({
        "transcript": encode_binary(transcript),
        "client_signature": encode_binary(client_signature),
        "server_signature": encode_binary(server_signature),
    })


def _signature_input(role: str, transcript: bytes) -> bytes:
    return f"SRSI-V2/sign/{role}".encode("ascii") + b"\x00" + transcript


def _pss() -> padding.PSS:
    return padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=32)


def sign(private: rsa.RSAPrivateKey, role: str, transcript: bytes) -> bytes:
    return private.sign(_signature_input(role, transcript), _pss(), hashes.SHA256())


def verify(public: rsa.RSAPublicKey, role: str, transcript: bytes, signature: bytes) -> None:
    try:
        public.verify(signature, _signature_input(role, transcript), _pss(), hashes.SHA256())
    except InvalidSignature as error:
        raise SessionKeyError("V2 negotiation rejected.") from error


def _oaep(hello: bytes) -> padding.OAEP:
    return padding.OAEP(
        mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(),
        label=b"SRSI-V2/OAEP\x00" + sha256(hello).digest(),
    )


def wrap_master(public: rsa.RSAPublicKey, hello: bytes, master: bytes) -> bytes:
    if len(master) != MASTER_BYTES:
        raise SessionKeyError("V2 negotiation rejected.")
    return public.encrypt(master, _oaep(hello))


def unwrap_master(private: rsa.RSAPrivateKey, hello: bytes, envelope: bytes) -> bytes:
    try:
        if len(envelope) != RSA_BYTES:
            raise ValueError
        master = private.decrypt(envelope, _oaep(hello))
        if len(master) != MASTER_BYTES:
            raise ValueError
    except ValueError as error:
        raise SessionKeyError("V2 negotiation rejected.") from error
    return master


def _confirmation_mac(key: bytes, role: str, transcript: bytes) -> hmac.HMAC:
    mac = hmac.HMAC(key, hashes.SHA256())
    mac.update(f"SRSI-V2/confirm/{role}".encode("ascii") + b"\x00" + transcript)
    return mac


def confirm(key: bytes, role: str, transcript: bytes) -> bytes:
    return _confirmation_mac(key, role, transcript).finalize()


def verify_confirmation(key: bytes, role: str, transcript: bytes, mac: bytes) -> None:
    try:
        _confirmation_mac(key, role, transcript).verify(mac)
    except InvalidSignature as error:
        raise SessionKeyError("V2 negotiation rejected.") from error
