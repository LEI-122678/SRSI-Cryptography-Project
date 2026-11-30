from dataclasses import dataclass, field
from hashlib import sha256

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


@dataclass(frozen=True, repr=False)
class DirectionKeys:
    traffic: bytes
    nonce: bytes
    confirmation: bytes


@dataclass(frozen=True)
class Schedule:
    client: DirectionKeys = field(repr=False)
    server: DirectionKeys = field(repr=False)


def hkdf_sha256(master: bytes, salt: bytes, info: bytes, size: int) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=size, salt=salt, info=info).derive(master)


def derive(master: bytes, transcript: bytes) -> Schedule:
    if len(master) != 32:
        raise ValueError("Expected a 32-byte master secret.")
    digest = sha256(transcript).digest()

    def direction(name: str) -> DirectionKeys:
        def expand(purpose: str, size: int) -> bytes:
            info = f"SRSI-V2/HKDF/{name}/{purpose}".encode("ascii") + b"\x00" + digest
            return hkdf_sha256(master, digest, info, size)

        return DirectionKeys(expand("traffic", 16), expand("nonce", 12), expand("confirmation", 32))

    return Schedule(direction("Agent1->Agent2"), direction("Agent2->Agent1"))
