import json
import secrets
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from common.crypto_utils import generate_key, public_key_fingerprint
from common.errors import CertificateError, SessionKeyError
from v2 import authentication as auth
from v2 import provisioning
from v2.key_schedule import derive, hkdf_sha256
from v2.protocol import canonical


@pytest.fixture(scope="module")
def key() -> rsa.RSAPrivateKey:
    return generate_key()


def _hello(*, session: str = "0" * 32, challenge: bytes = b"a" * 32) -> bytes:
    return auth.hello_transcript(session, "1" * 64, "2" * 64, b"b" * 32, challenge)


def test_canonical_serialization() -> None:
    assert canonical({"z": 2, "a": "x\n"}) == b'{"a":"x\\n","z":2}'
    parsed = json.loads(_hello())
    assert parsed["version"] == 2
    assert parsed["initiator"] == "Agent1" and parsed["responder"] == "Agent2"
    assert parsed["client_certificate"] != parsed["server_certificate"]


def test_pss_signature_verifies(key: rsa.RSAPrivateKey) -> None:
    data = auth.auth_transcript(_hello(), b"envelope")
    signature = auth.sign(key, "Agent1", data)
    assert len(signature) == 256
    auth.verify(key.public_key(), "Agent1", data, signature)


@pytest.mark.parametrize("change", ["signature", "challenge", "previous-session", "envelope", "role"])
def test_negative_pss_binding(key: rsa.RSAPrivateKey, change: str) -> None:
    transcript = auth.auth_transcript(_hello(), b"envelope")
    signature = auth.sign(key, "Agent1", transcript)
    role = "Agent1"
    if change == "signature":
        signature = signature[:-1] + bytes([signature[-1] ^ 1])
    elif change == "challenge":
        transcript = auth.auth_transcript(_hello(challenge=b"x" * 32), b"envelope")
    elif change == "previous-session":
        transcript = auth.auth_transcript(_hello(session="f" * 32), b"envelope")
    elif change == "envelope":
        transcript = auth.auth_transcript(_hello(), b"changed")
    else:
        role = "Agent2"
    with pytest.raises(SessionKeyError, match="negotiation rejected"):
        auth.verify(key.public_key(), role, transcript, signature)


def test_oaep_master_round_trip(key: rsa.RSAPrivateKey) -> None:
    master = secrets.token_bytes(32)
    envelope = auth.wrap_master(key.public_key(), _hello(), master)
    assert len(envelope) == 256
    if auth.unwrap_master(key, _hello(), envelope) != master:
        pytest.fail("Master secret did not round trip.", pytrace=False)


@pytest.mark.parametrize("change", ["envelope", "label"])
def test_negative_oaep(key: rsa.RSAPrivateKey, change: str) -> None:
    envelope = auth.wrap_master(key.public_key(), _hello(), secrets.token_bytes(32))
    hello = _hello()
    if change == "envelope":
        envelope = envelope[:-1] + bytes([envelope[-1] ^ 1])
    else:
        hello = _hello(challenge=b"c" * 32)
    with pytest.raises(SessionKeyError, match="negotiation rejected"):
        auth.unwrap_master(key, hello, envelope)


def test_rfc5869_hkdf_vector() -> None:
    output = hkdf_sha256(
        b"\x0b" * 22, bytes(range(13)), bytes(range(0xF0, 0xFA)), 42,
    )
    assert output.hex() == "3cb25f25faacd57a90434f64d0362f2a2d2d0a90cf1a5a4c5db02d56ecc4c5bf34007208d5b887185865"


def test_schedule_separates_each_direction_and_purpose() -> None:
    master = secrets.token_bytes(32)
    schedule = derive(master, b"confirmed transcript")
    assert schedule == derive(master, b"confirmed transcript")
    assert schedule != derive(master, b"different transcript")
    values = [
        value for direction in (schedule.client, schedule.server)
        for value in (direction.traffic, direction.nonce, direction.confirmation)
    ]
    assert [len(value) for value in values] == [16, 12, 32] * 2
    if len({value[:12] for value in values}) != 6:
        pytest.fail("Derived outputs share a prefix.", pytrace=False)


def test_hmac_confirmation() -> None:
    key = derive(secrets.token_bytes(32), b"context").client.confirmation
    mac = auth.confirm(key, "Agent1", b"context")
    assert len(mac) == 32
    auth.verify_confirmation(key, "Agent1", b"context", mac)


@pytest.mark.parametrize("change", ["tag", "role", "transcript", "key"])
def test_negative_hmac_confirmation(change: str) -> None:
    schedule = derive(secrets.token_bytes(32), b"context")
    key, role, transcript = schedule.client.confirmation, "Agent1", b"context"
    mac = auth.confirm(key, role, transcript)
    if change == "tag":
        mac = mac[:-1] + bytes([mac[-1] ^ 1])
    elif change == "role":
        role = "Agent2"
    elif change == "transcript":
        transcript = b"changed context"
    else:
        key = schedule.server.confirmation
    with pytest.raises(SessionKeyError, match="negotiation rejected"):
        auth.verify_confirmation(key, role, transcript, mac)


def test_known_aes128_gcm_empty_vector() -> None:
    assert AESGCM(bytes(16)).encrypt(bytes(12), b"", None).hex() == "58e2fccefa7e3061367f1d57a4e7455a"


def test_authorization_is_idempotent_and_public_spki_is_required(tmp_path: Path) -> None:
    fingerprint = public_key_fingerprint(generate_key().public_key())
    provisioning.authorize(tmp_path, "Agent1", fingerprint)
    provisioning.authorize(tmp_path, "Agent1", fingerprint)
    with pytest.raises(CertificateError):
        provisioning.authorize(tmp_path, "Agent1", public_key_fingerprint(generate_key().public_key()))
    assert provisioning.required_fingerprint(tmp_path, "Agent1") == fingerprint
