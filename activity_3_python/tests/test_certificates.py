import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import Encoding

from common import certificates as certs
from common import storage
from common.crypto_utils import generate_key
from common.errors import CertificateError, ExpiredCertificate, StorageError

TestPKI = tuple[rsa.RSAPrivateKey, x509.Certificate, rsa.RSAPrivateKey]


@pytest.fixture(scope="module")
def pki() -> TestPKI:
    root_key = generate_key()
    return root_key, certs.create_root(root_key), generate_key()


def test_root_self_signature_and_profile(pki: TestPKI) -> None:
    root_key, root, _ = pki
    certs.validate_root(root)
    certs.require_matching_key(root, root_key)
    assert root.issuer == root.subject
    assert (root.not_valid_after_utc - root.not_valid_before_utc).days == 1825
    assert root.extensions.get_extension_for_class(x509.BasicConstraints).value.path_length == 0


def test_csr_and_certificate_issuance(pki: TestPKI) -> None:
    root_key, root, private = pki
    csr = certs.create_csr("Agent1", private)
    key = certs.validate_csr(csr, "Agent1")
    leaf = certs.issue_agent("Agent1", key, root, root_key)
    assert certs.validate_agent(leaf, root, "Agent1") == key
    certs.require_matching_key(leaf, private)
    assert (leaf.not_valid_after_utc - leaf.not_valid_before_utc).days == 365
    assert leaf.extensions.get_extension_for_class(x509.KeyUsage).value.key_encipherment


def test_certificate_key_mismatch(pki: TestPKI) -> None:
    root_key, root, private = pki
    leaf = certs.issue_agent("Agent1", private.public_key(), root, root_key)
    with pytest.raises(CertificateError, match="does not match"):
        certs.require_matching_key(leaf, generate_key())


def test_certificate_from_unknown_ca(pki: TestPKI) -> None:
    root_key, root, private = pki
    leaf = certs.issue_agent("Agent1", private.public_key(), root, root_key)
    other = certs.create_root(generate_key())
    with pytest.raises(CertificateError):
        certs.validate_agent(leaf, other, "Agent1")


def test_expired_certificate(pki: TestPKI) -> None:
    root_key, root, private = pki
    leaf = certs.issue_agent("Agent1", private.public_key(), root, root_key,
                            now=datetime.now(timezone.utc) - timedelta(days=366))
    with pytest.raises(ExpiredCertificate, match="expired"):
        certs.validate_agent(leaf, root, "Agent1")


def test_tampered_certificate_signature(pki: TestPKI) -> None:
    root_key, root, private = pki
    der = bytearray(certs.issue_agent("Agent1", private.public_key(), root, root_key).public_bytes(Encoding.DER))
    der[-1] ^= 1
    with pytest.raises(CertificateError, match="signature"):
        certs.validate_agent(x509.load_der_x509_certificate(bytes(der)), root, "Agent1")


def test_unexpected_identity(pki: TestPKI) -> None:
    root_key, root, private = pki
    leaf = certs.issue_agent("Agent1", private.public_key(), root, root_key)
    with pytest.raises(CertificateError, match="identity"):
        certs.validate_agent(leaf, root, "Agent2")


def test_wrong_ca_profile(pki: TestPKI) -> None:
    root_key, root, _ = pki
    leaf = certs.issue_agent("Agent2", generate_key().public_key(), root, root_key)
    with pytest.raises(CertificateError, match="Controller identity"):
        certs.validate_root(leaf)


def test_bad_csr_signature(pki: TestPKI) -> None:
    _, _, private = pki
    der = bytearray(certs.create_csr("Agent1", private).public_bytes(Encoding.DER))
    der[-1] ^= 1
    with pytest.raises(CertificateError, match="signature"):
        certs.validate_csr(x509.load_der_x509_csr(bytes(der)), "Agent1")


@pytest.mark.parametrize("identity,claim", [("Agent3", "Agent3"), ("Agent2", "Agent1")])
def test_unauthorized_csr_identity(pki: TestPKI, identity: str, claim: str) -> None:
    _, _, private = pki
    with pytest.raises(CertificateError, match="identity"):
        certs.validate_csr(certs.create_csr(identity, private), claim)


def test_controller_identity_survives_restart(tmp_path: Path) -> None:
    password = secrets.token_bytes(32)
    with pytest.raises(StorageError, match="missing"):
        storage.controller_identity(tmp_path, password)
    _, root = storage.controller_identity(tmp_path, password, initialize=True)
    _, restarted = storage.controller_identity(tmp_path, password)
    assert restarted == root
    with pytest.raises(StorageError, match="unlocked"):
        storage.controller_identity(tmp_path, secrets.token_bytes(32), initialize=True)
    assert (tmp_path / storage.ROOT_FILE).read_bytes() == root.public_bytes(Encoding.PEM)


def test_issuance_persists_and_binds_identity_to_key(tmp_path: Path, pki: TestPKI) -> None:
    root_key, root, private = pki
    request = certs.create_csr("Agent1", private)
    first, issued = storage.register_certificate(tmp_path, "Agent1", request, root_key, root)
    reused, reissued = storage.register_certificate(tmp_path, "Agent1", request, root_key, root)
    other, _ = storage.register_certificate(tmp_path, "Agent2", certs.create_csr("Agent2", generate_key()), root_key, root)
    assert issued and not reissued and reused == first
    assert first.serial_number != other.serial_number
    with pytest.raises(CertificateError, match="different key"):
        storage.register_certificate(tmp_path, "Agent1", certs.create_csr("Agent1", generate_key()), root_key, root)
