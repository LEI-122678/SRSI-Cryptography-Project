import os
import hmac
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import Encoding

from common import certificates
from common.crypto_utils import generate_key, protect_key, public_key_fingerprint, unlock_key
from common.errors import CertificateError, ExpiredCertificate, StorageError

ROOT_FILE = Path("identity/controller.crt")
ROOT_KEY = Path("identity/controller.key")
AGENT_KEY = Path("private/agent.key")
AGENT_CERT = Path("agent.crt")
TRUSTED_ROOT = Path("trusted-root.crt")
ISSUANCE_DB = "issued.sqlite3"


def _write_new(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags, 0o600), "wb") as file:
        file.write(data)


def controller_identity(
    store: Path, password: bytes, *, initialize: bool = False
) -> tuple[rsa.RSAPrivateKey, x509.Certificate]:
    identity = (store / ROOT_FILE).parent
    if not identity.exists() and initialize:
        store.mkdir(parents=True, exist_ok=True)
        key = generate_key()
        root = certificates.create_root(key)
        with tempfile.TemporaryDirectory(dir=store, prefix=".identity-") as stage:
            temporary = Path(stage)
            _write_new(temporary / ROOT_KEY.name, protect_key(key, password))
            _write_new(temporary / ROOT_FILE.name, root.public_bytes(Encoding.PEM))
            temporary.rename(identity)
    if not (store / ROOT_KEY).is_file() or not (store / ROOT_FILE).is_file():
        raise StorageError("Controller identity is missing or incomplete. Use --initialize for a new store.")
    key = unlock_key((store / ROOT_KEY).read_bytes(), password)
    root = x509.load_pem_x509_certificate((store / ROOT_FILE).read_bytes())
    certificates.validate_root(root)
    certificates.require_matching_key(root, key)
    return key, root


def agent_key(store: Path, password: bytes) -> rsa.RSAPrivateKey:
    path = store / AGENT_KEY
    if path.exists():
        return unlock_key(path.read_bytes(), password)
    if (store / AGENT_CERT).exists():
        raise StorageError("Agent certificate exists without its private key.")
    key = generate_key()
    _write_new(path, protect_key(key, password))
    return key


def save_agent_certificate(store: Path, cert: x509.Certificate) -> None:
    with tempfile.TemporaryDirectory(dir=store, prefix=".certificate-") as stage:
        path = Path(stage) / AGENT_CERT
        _write_new(path, cert.public_bytes(Encoding.PEM))
        path.replace(store / AGENT_CERT)


def register_certificate(
    store: Path, identity: str, csr: x509.CertificateSigningRequest,
    root_key: rsa.RSAPrivateKey, root: x509.Certificate, *, required_fingerprint: str | None = None,
) -> tuple[x509.Certificate, bool]:
    key = certificates.validate_csr(csr, identity)
    if required_fingerprint is not None and not hmac.compare_digest(public_key_fingerprint(key), required_fingerprint):
        raise CertificateError("CSR key is not provisioned for this identity.")
    with closing(sqlite3.connect(store / ISSUANCE_DB)) as database, database:
        database.execute(
            "CREATE TABLE IF NOT EXISTS issued "
            "(serial TEXT PRIMARY KEY, identity TEXT NOT NULL, certificate BLOB NOT NULL)"
        )
        database.execute("BEGIN IMMEDIATE")
        row = database.execute(
            "SELECT certificate FROM issued WHERE identity = ? ORDER BY rowid DESC LIMIT 1", (identity,)
        ).fetchone()
        if row is not None:
            previous = x509.load_der_x509_certificate(row[0])
            if previous.public_key() != key:
                raise CertificateError("Identity already registered with a different key.")
            try:
                certificates.validate_agent(previous, root, identity)
            except ExpiredCertificate:
                pass
            else:
                return previous, False
        for _ in range(4):
            cert = certificates.issue_agent(identity, key, root, root_key)
            insert = database.execute(
                "INSERT OR IGNORE INTO issued VALUES (?, ?, ?)",
                (format(cert.serial_number, "x"), identity, cert.public_bytes(Encoding.DER)),
            )
            if insert.rowcount == 1:
                return cert, True
        raise StorageError("Could not allocate a unique certificate serial.")
