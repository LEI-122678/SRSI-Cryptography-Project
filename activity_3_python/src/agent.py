import argparse
from pathlib import Path
from socket import socket

from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import Encoding

from common import certificates, storage, transport
from common.cli import add_connection_options, event, loopback, port, positive_seconds, read_password
from common.crypto_utils import public_key_fingerprint
from common.errors import CertificateError, ExpiredCertificate, LabError, SessionKeyError, StorageError
from common.protocol import MAX_DOCUMENT, decode_binary, encode_binary
from v1 import messaging, session
from v2 import handshake, messaging as messaging_v2, protocol as wire_v2


def enroll(
    role: str, store: Path, password: bytes, controller: transport.Endpoint, timeout: float, protocol: str = "v1",
) -> tuple[rsa.RSAPrivateKey, x509.Certificate, x509.Certificate]:
    trusted = store / storage.TRUSTED_ROOT
    if not trusted.is_file():
        raise StorageError("Provision the trusted Controller certificate before starting the Agent.")
    root = x509.load_pem_x509_certificate(trusted.read_bytes())
    certificates.validate_root(root)
    if protocol == "v2" and not (store / storage.AGENT_KEY).is_file():
        raise StorageError("Provision the Agent key locally before enrolling with V2.")
    key = storage.agent_key(store, password)
    local = store / storage.AGENT_CERT
    if local.is_file():
        cert = x509.load_pem_x509_certificate(local.read_bytes())
        certificates.require_matching_key(cert, key)
        try:
            certificates.validate_agent(cert, root, role)
        except ExpiredCertificate:
            pass
        else:
            event(role, "local_certificate_validated", **certificates.public_details(cert))
            return key, cert, root

    csr = certificates.create_csr(role, key)
    wire = wire_v2 if protocol == "v2" else transport
    with transport.open_connection(controller, timeout) as connection:
        wire.send(connection, "REGISTER_REQUEST", agent_id=role, csr=encode_binary(csr.public_bytes(Encoding.DER)))
        event(role, "registration_sent", kind="REGISTER_REQUEST")
        reply = wire.expect(connection, "REGISTER_RESPONSE")
    if reply.fields["agent_id"] != role:
        raise CertificateError("Registration reply has the wrong identity.")
    returned_root = decode_binary(str(reply.fields["root"]), MAX_DOCUMENT)
    if returned_root != root.public_bytes(Encoding.DER):
        raise CertificateError("Reply does not match the provisioned trust anchor.")
    cert = x509.load_der_x509_certificate(decode_binary(str(reply.fields["certificate"]), MAX_DOCUMENT))
    certificates.validate_agent(cert, root, role)
    certificates.require_matching_key(cert, key)
    storage.save_agent_certificate(store, cert)
    event(role, "registration_validated", kind="REGISTER_RESPONSE", **certificates.public_details(cert))
    return key, cert, root


def converse(
    connection: socket, role: str, key: rsa.RSAPrivateKey, cert: x509.Certificate,
    root: x509.Certificate, demo: bool, protocol: str = "v1",
) -> None:
    if protocol == "v2":
        secure = handshake.negotiate(connection, role, cert, root, key)
        messaging_v2.run_dialog(connection, role, secure, demo=demo)
        event(role, "session_closed", session=secure.identifier)
        return
    current = (
        session.initiate(connection, cert, root) if role == "Agent1"
        else session.respond(connection, cert, root, key)
    )
    messaging.run_dialog(connection, role, current, demo=demo)
    event(role, "session_closed", session=current.identifier)


def main() -> int:
    parser = argparse.ArgumentParser(description="SRSI laboratory Agent")
    parser.add_argument("action", choices=["connect", "listen", "provision"], help="connect = Agent1, listen = Agent2")
    parser.add_argument("--protocol", choices=["v1", "v2"], default="v2", help="Wire protocol (default: v2)")
    parser.add_argument("--agent-id", choices=sorted(certificates.AGENT_NAMES), help="Local identity for provision")
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--controller-host", type=loopback, default=transport.DEFAULT_HOST)
    parser.add_argument("--controller-port", type=port, default=5000)
    parser.add_argument("--host", type=loopback, default=transport.DEFAULT_HOST)
    parser.add_argument("--port", type=port, default=5002)
    parser.add_argument("--source-port", type=port, default=0, help="Optional local Agent1 TCP port")
    parser.add_argument("--accept-timeout", type=positive_seconds, default=300.0)
    parser.add_argument("--demo", action="store_true", help="Run the built-in fictional message dialogue")
    add_connection_options(parser)
    args = parser.parse_args()
    if args.action == "provision" and (args.protocol != "v2" or not args.agent_id):
        parser.error("provision requires --protocol v2 and --agent-id.")
    role = args.agent_id if args.action == "provision" else ("Agent1" if args.action == "connect" else "Agent2")
    if args.controller_port == 0 or (role == "Agent1" and args.port == 0):
        parser.error("Remote TCP endpoints must have a nonzero port.")
    store = args.store / "v2" if args.protocol == "v2" else args.store
    try:
        password = read_password(args.password_stdin)
        if args.action == "provision":
            key = storage.agent_key(store, password)
            event(role, "key_provisioned", spki_sha256=public_key_fingerprint(key.public_key()))
            return 0
        key, cert, root = enroll(
            role, store, password,
            (args.controller_host, args.controller_port), args.timeout, args.protocol,
        )
        endpoint = (args.host, args.port)
        if role == "Agent2":
            with transport.open_listener(endpoint) as listener:
                listener.settimeout(args.accept_timeout)
                host, bound_port = listener.getsockname()
                event(role, "listening", host=host, port=bound_port)
                connection, _ = listener.accept()
            with connection:
                connection.settimeout(args.timeout)
                converse(connection, role, key, cert, root, args.demo, args.protocol)
        else:
            with transport.open_connection(endpoint, args.timeout, args.source_port) as connection:
                converse(connection, role, key, cert, root, args.demo, args.protocol)
    except KeyboardInterrupt:
        event(role, "stopped")
        return 1
    except SessionKeyError:
        event(role, "session_failed", status="error", kind="NEGOTIATION" if args.protocol == "v2" else "SESSION_KEY")
        return 1
    except (LabError, OSError, ValueError) as error:
        reason = str(error) if isinstance(error, LabError) else type(error).__name__
        event(role, "agent_failed", status="error", reason=reason)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
