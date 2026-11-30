from dataclasses import dataclass, field

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from common.errors import ProtocolError
from common.protocol import MAX_TEXT, decode_binary, encode_binary
from v2.key_schedule import Schedule
from v2.protocol import RECORD_TYPES, VERSION, Message, canonical

RECORD_LIMIT = 1 << 20
TAG_BYTES = 16


def nonce_for(base: bytes, sequence: int) -> bytes:
    if len(base) != 12 or not 0 <= sequence < RECORD_LIMIT:
        raise ProtocolError("Protected record limit exceeded.")
    return (int.from_bytes(base, "big") ^ sequence).to_bytes(12, "big")


def associated_data(session: str, source: str, destination: str, kind: str, sequence: int) -> bytes:
    return canonical({
        "version": VERSION, "session": session, "source": source, "destination": destination,
        "type": kind, "sequence": sequence,
    })


@dataclass
class RecordState:
    session: str
    source: str
    destination: str
    cipher: AESGCM = field(repr=False)
    base: bytes = field(repr=False)
    sequence: int = field(default=0, init=False)

    def _parameters(self, kind: str) -> tuple[bytes, bytes]:
        if kind not in RECORD_TYPES or (kind == "ENCRYPTED_MESSAGE" and self.sequence >= RECORD_LIMIT - 1):
            raise ProtocolError("Protected record rejected.")
        return (
            nonce_for(self.base, self.sequence),
            associated_data(self.session, self.source, self.destination, kind, self.sequence),
        )

    def seal(self, kind: str, text: str = "") -> dict[str, str | int]:
        raw = text.encode("utf-8")
        if len(raw) > MAX_TEXT or (kind != "ENCRYPTED_MESSAGE" and raw):
            raise ProtocolError("Protected record rejected.")
        nonce, aad = self._parameters(kind)
        ciphertext = self.cipher.encrypt(nonce, raw, aad)
        fields = {
            "session": self.session, "source": self.source, "destination": self.destination,
            "sequence": self.sequence, "ciphertext": encode_binary(ciphertext),
        }
        self.sequence += 1
        return fields

    def open(self, frame: Message) -> tuple[str, int]:
        if (
            frame.fields.get("session") != self.session
            or frame.fields.get("source") != self.source or frame.fields.get("destination") != self.destination
            or type(frame.fields.get("sequence")) is not int or frame.fields.get("sequence") != self.sequence
        ):
            raise ProtocolError("Protected record rejected.")
        nonce, aad = self._parameters(frame.kind)
        try:
            ciphertext = decode_binary(frame.text("ciphertext"), MAX_TEXT + TAG_BYTES)
            raw = self.cipher.decrypt(nonce, ciphertext, aad)
            if frame.kind != "ENCRYPTED_MESSAGE" and raw:
                raise ValueError
            text = raw.decode("utf-8")
        except (InvalidTag, ValueError, ProtocolError) as error:
            raise ProtocolError("Protected record rejected.") from error
        self.sequence += 1
        return text, len(raw)


@dataclass
class Session:
    identifier: str
    outbound: RecordState
    inbound: RecordState

    @classmethod
    def established(cls, identifier: str, role: str, schedule: Schedule) -> "Session":
        to_server = RecordState(identifier, "Agent1", "Agent2", AESGCM(schedule.client.traffic), schedule.client.nonce)
        to_client = RecordState(identifier, "Agent2", "Agent1", AESGCM(schedule.server.traffic), schedule.server.nonce)
        return cls(identifier, to_server, to_client) if role == "Agent1" else cls(identifier, to_client, to_server)
