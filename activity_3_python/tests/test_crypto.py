import secrets

import pytest
from cryptography.hazmat.primitives.asymmetric import padding

from common.crypto_utils import generate_key, protect_key, unlock_key
from common.errors import ProtocolError, SessionKeyError, StorageError
from common.protocol import MAX_TEXT
from v1.messaging import decrypt_text, encrypt_text
from v1.session import generate_session_key, unwrap_key, wrap_key


def test_rsa_key_and_encrypted_pkcs8() -> None:
    key = generate_key()
    password = secrets.token_bytes(32)
    pem = protect_key(key, password)
    assert key.key_size == 2048
    assert pem.startswith(b"-----BEGIN ENCRYPTED PRIVATE KEY-----")
    assert unlock_key(pem, password).public_key() == key.public_key()


def test_wrong_password_is_rejected() -> None:
    pem = protect_key(generate_key(), secrets.token_bytes(32))
    with pytest.raises(StorageError, match="could not be unlocked"):
        unlock_key(pem, secrets.token_bytes(32))


def test_rsa_session_matches_ascii_hex() -> None:
    private = generate_key()
    key = generate_session_key()
    assert len(key) == 16
    if generate_session_key() == key:
        pytest.fail("Consecutive keys were unexpectedly equal.", pytrace=False)
    envelope = wrap_key(key, private.public_key())
    assert len(envelope) == 256
    if private.decrypt(envelope, padding.PKCS1v15()) != key.hex().encode("ascii"):
        pytest.fail("The RSA payload did not contain 32 ASCII hexadecimal characters.", pytrace=False)
    if unwrap_key(envelope, private) != key:
        pytest.fail("The recovered session key differed.", pytrace=False)


def test_wrong_rsa_key_cannot_recover_original() -> None:
    secret = generate_session_key()
    envelope = wrap_key(secret, generate_key().public_key())
    try:
        obtained = unwrap_key(envelope, generate_key())
    except SessionKeyError:
        return
    if obtained == secret:
        pytest.fail("An unrelated RSA key recovered the original secret.", pytrace=False)


def test_rsa_payload_with_invalid_hex_is_rejected() -> None:
    private = generate_key()
    envelope = private.public_key().encrypt(b"G" * 32, padding.PKCS1v15())
    with pytest.raises(SessionKeyError, match="Session establishment failed"):
        unwrap_key(envelope, private)


@pytest.mark.parametrize(
    "message,byte_count",
    [("", 0), ("OK", 2), ("a" * 16, 16), ("Olá, João!\r\n", 14), ("x" * MAX_TEXT, MAX_TEXT)],
    ids=["empty", "short", "full-block", "portuguese", "maximum"],
)
def test_aes_round_trip_with_pkcs7(message: str, byte_count: int) -> None:
    key = generate_session_key()
    assert len(message.encode("utf-8")) == byte_count
    encrypted = encrypt_text(key, message)
    assert len(encrypted) == (byte_count // 16 + 1) * 16
    assert decrypt_text(key, encrypted) == message


def test_application_size_limit() -> None:
    with pytest.raises(ProtocolError, match="length"):
        encrypt_text(generate_session_key(), "a" * (MAX_TEXT + 1))


def test_misaligned_ciphertext_is_rejected() -> None:
    with pytest.raises(ProtocolError, match="Invalid encrypted message"):
        decrypt_text(generate_session_key(), b"\x00" * 15)
