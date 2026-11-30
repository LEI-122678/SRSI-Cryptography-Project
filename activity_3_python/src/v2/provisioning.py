import re
import sqlite3
from contextlib import closing
from pathlib import Path

from common.certificates import AGENT_NAMES
from common.errors import CertificateError

DATABASE = "authorizations.sqlite3"
FINGERPRINT = re.compile(r"[0-9a-f]{64}")


def authorize(store: Path, identity: str, fingerprint: str) -> None:
    if identity not in AGENT_NAMES or not FINGERPRINT.fullmatch(fingerprint):
        raise CertificateError("Invalid identity or SPKI fingerprint.")
    with closing(sqlite3.connect(store / DATABASE)) as database, database:
        database.execute("CREATE TABLE IF NOT EXISTS authorized (identity TEXT PRIMARY KEY, fingerprint TEXT NOT NULL)")
        database.execute("BEGIN IMMEDIATE")
        current = database.execute("SELECT fingerprint FROM authorized WHERE identity=?", (identity,)).fetchone()
        if current is None:
            database.execute("INSERT INTO authorized VALUES (?, ?)", (identity, fingerprint))
        elif current[0] != fingerprint:
            raise CertificateError("Administrative authorization already exists for a different key.")


def required_fingerprint(store: Path, identity: str) -> str:
    path = store / DATABASE
    if identity in AGENT_NAMES and path.is_file():
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as database:
            current = database.execute("SELECT fingerprint FROM authorized WHERE identity=?", (identity,)).fetchone()
        if current is not None:
            return str(current[0])
    raise CertificateError("No administrative authorization for this identity.")
