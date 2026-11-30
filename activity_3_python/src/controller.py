import argparse
import sqlite3
from pathlib import Path
from socket import socket

from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import Encoding

from common import certificates, storage, transport
from common.cli import add_connection_options, event, loopback, port, read_password
from common.errors import LabError, ProtocolError
from common.protocol import MAX_DOCUMENT, decode_binary, encode_binary
from v2 import protocol as wire_v2, provisioning

ROLE = "Controller"


def handle_registration(
    connection: socket, store: Path, key: rsa.RSAPrivateKey, root: x509.Certificate, protocol: str = "v1",
) -> None:
    wire = wire_v2 if protocol == "v2" else transport
    try:
        request = wire.expect(connection, "REGISTER_REQUEST")
        identity = str(request.fields["agent_id"])
        csr = x509.load_der_x509_csr(decode_binary(str(request.fields["csr"]), MAX_DOCUMENT))
        fingerprint = provisioning.required_fingerprint(store, identity) if protocol == "v2" else None
        cert, issued = storage.register_certificate(store, identity, csr, key, root, required_fingerprint=fingerprint)
        if fingerprint is not None:
            event(ROLE, "authorization_verified", kind="REGISTER_REQUEST", agent_id=identity, spki_sha256=fingerprint)
    except (ProtocolError, LabError, ValueError) as error:
        event(ROLE, "registration_rejected", status="rejected", kind="ERROR", reason=type(error).__name__)
        try:
            wire.send(connection, "ERROR", code="request_rejected")
        except ProtocolError:
            pass
        return
    event(ROLE, "certificate_issued" if issued else "certificate_reused", kind="REGISTER_REQUEST", **certificates.public_details(cert))
    try:
        wire.send(
            connection, "REGISTER_RESPONSE", agent_id=identity,
            certificate=encode_binary(cert.public_bytes(Encoding.DER)),
            root=encode_binary(root.public_bytes(Encoding.DER)),
        )
    except ProtocolError as error:
        event(ROLE, "registration_reply_failed", status="error", kind="REGISTER_RESPONSE", reason=type(error).__name__)
    else:
        event(ROLE, "registration_reply", kind="REGISTER_RESPONSE", agent_id=identity)


def serve(
    store: Path, key: rsa.RSAPrivateKey, root: x509.Certificate,
    address: transport.Endpoint, timeout: float, max_requests: int, protocol: str = "v1",
) -> None:
    with transport.open_listener(address) as listener:
        listener.settimeout(1.0)
        host, bound_port = listener.getsockname()
        event(ROLE, "listening", host=host, port=bound_port)
        requests = 0
        while max_requests == 0 or requests < max_requests:
            try:
                connection, _ = listener.accept()
            except TimeoutError:
                continue
            with connection:
                connection.settimeout(timeout)
                handle_registration(connection, store, key, root, protocol)
            requests += 1
    event(ROLE, "stopped", requests=requests)


def main() -> int:
    parser = argparse.ArgumentParser(description="SRSI laboratory Controller")
    parser.add_argument("action", choices=["init", "serve", "authorize"])
    parser.add_argument("--protocol", choices=["v1", "v2"], default="v2", help="Wire protocol (default: v2)")
    parser.add_argument("--store", required=True, type=Path)
    parser.add_argument("--agent-id", choices=sorted(certificates.AGENT_NAMES))
    parser.add_argument("--fingerprint", help="Authorized SHA-256 of the Agent's DER SPKI, in lowercase hexadecimal")
    parser.add_argument("--initialize", action="store_true", help="Create an identity only if the store is new")
    parser.add_argument("--bind", type=loopback, default=transport.DEFAULT_HOST)
    parser.add_argument("--port", type=port, default=5000)
    parser.add_argument("--max-requests", type=int, default=0, help="Stop after N connections; 0 keeps serving")
    add_connection_options(parser)
    args = parser.parse_args()
    if args.max_requests < 0:
        parser.error("--max-requests must be nonnegative")
    if args.action == "authorize" and (args.protocol != "v2" or not args.agent_id or not args.fingerprint or args.initialize):
        parser.error("authorize requires --protocol v2, --agent-id, --fingerprint and an existing CA.")
    store = args.store / "v2" if args.protocol == "v2" else args.store
    try:
        key, root = storage.controller_identity(
            store, read_password(args.password_stdin),
            initialize=args.action == "init" or args.initialize,
        )
        event(ROLE, "identity_ready", **certificates.public_details(root))
        if args.action == "authorize":
            provisioning.authorize(store, args.agent_id, args.fingerprint)
            event(ROLE, "agent_authorized", agent_id=args.agent_id, spki_sha256=args.fingerprint)
        elif args.action == "serve":
            serve(store, key, root, (args.bind, args.port), args.timeout, args.max_requests, args.protocol)
    except KeyboardInterrupt:
        event(ROLE, "stopped")
    except (LabError, OSError, ValueError, sqlite3.Error) as error:
        reason = str(error) if isinstance(error, LabError) else type(error).__name__
        event(ROLE, "controller_failed", status="error", reason=reason)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
