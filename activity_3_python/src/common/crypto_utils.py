import hashlib

from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from common.errors import StorageError

RSA_BITS = 2048
RSA_EXPONENT = 65537


def generate_key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=RSA_EXPONENT, key_size=RSA_BITS)


def public_key_fingerprint(key: rsa.RSAPublicKey) -> str:
    spki = key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    return hashlib.sha256(spki).hexdigest()


def has_lab_rsa_profile(key: object) -> bool:
    return (
        isinstance(key, rsa.RSAPublicKey)
        and key.key_size == RSA_BITS
        and key.public_numbers().e == RSA_EXPONENT
    )


def protect_key(key: rsa.RSAPrivateKey, password: bytes) -> bytes:
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.BestAvailableEncryption(password),
    )


def unlock_key(pem: bytes, password: bytes) -> rsa.RSAPrivateKey:
    if not pem.startswith(b"-----BEGIN ENCRYPTED PRIVATE KEY-----"):
        raise StorageError("Expected an encrypted PKCS#8 private key.")
    try:
        key = serialization.load_pem_private_key(pem, password)
    except (ValueError, TypeError, UnsupportedAlgorithm) as error:
        raise StorageError("Private key could not be unlocked.") from error
    if not isinstance(key, rsa.RSAPrivateKey) or not has_lab_rsa_profile(key.public_key()):
        raise StorageError("Unexpected private key profile.")
    return key
