from datetime import datetime, timedelta, timezone

from cryptography import x509
from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtensionOID, NameOID, SignatureAlgorithmOID

from common.crypto_utils import has_lab_rsa_profile
from common.errors import CertificateError, ExpiredCertificate

ROOT_NAME = "Controller"
AGENT_NAMES = frozenset({"Agent1", "Agent2"})
ROOT_DAYS = 1825
AGENT_DAYS = 365
SIGNATURE = SignatureAlgorithmOID.RSA_WITH_SHA256


def subject_name(identity: str) -> x509.Name:
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, identity)])


def _usage(is_ca: bool) -> x509.KeyUsage:
    return x509.KeyUsage(
        digital_signature=not is_ca,
        content_commitment=False,
        key_encipherment=not is_ca,
        data_encipherment=False,
        key_agreement=False,
        key_cert_sign=is_ca,
        crl_sign=is_ca,
        encipher_only=False,
        decipher_only=False,
    )


def _build_certificate(
    subject: x509.Name,
    issuer: x509.Name,
    public_key: rsa.RSAPublicKey,
    signer: rsa.RSAPrivateKey,
    *,
    is_ca: bool,
    now: datetime,
) -> x509.Certificate:
    days = ROOT_DAYS if is_ca else AGENT_DAYS
    return (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(public_key)
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + timedelta(days=days))
        .add_extension(x509.BasicConstraints(ca=is_ca, path_length=0 if is_ca else None), critical=True)
        .add_extension(_usage(is_ca), critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(public_key), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(signer.public_key()), critical=False)
        .sign(signer, hashes.SHA256())
    )


def create_root(key: rsa.RSAPrivateKey, *, now: datetime | None = None) -> x509.Certificate:
    name = subject_name(ROOT_NAME)
    return _build_certificate(name, name, key.public_key(), key, is_ca=True, now=now or datetime.now(timezone.utc))


def create_csr(identity: str, key: rsa.RSAPrivateKey) -> x509.CertificateSigningRequest:
    return x509.CertificateSigningRequestBuilder().subject_name(subject_name(identity)).sign(key, hashes.SHA256())


def validate_csr(csr: x509.CertificateSigningRequest, identity: str) -> rsa.RSAPublicKey:
    if identity not in AGENT_NAMES or csr.subject != subject_name(identity):
        raise CertificateError("CSR identity is outside the registration policy.")
    try:
        key = csr.public_key()
        valid = csr.signature_algorithm_oid == SIGNATURE and csr.is_signature_valid
    except (ValueError, UnsupportedAlgorithm) as error:
        raise CertificateError("Invalid CSR signature or key profile.") from error
    if not isinstance(key, rsa.RSAPublicKey) or not has_lab_rsa_profile(key) or not valid:
        raise CertificateError("Invalid CSR signature or key profile.")
    return key


def issue_agent(
    identity: str,
    public_key: rsa.RSAPublicKey,
    root: x509.Certificate,
    root_key: rsa.RSAPrivateKey,
    *,
    now: datetime | None = None,
) -> x509.Certificate:
    if identity not in AGENT_NAMES or not has_lab_rsa_profile(public_key):
        raise CertificateError("Invalid identity or key for issuance.")
    return _build_certificate(
        subject_name(identity), root.subject, public_key, root_key,
        is_ca=False, now=now or datetime.now(timezone.utc),
    )


def _check_profile(cert: x509.Certificate, issuer: x509.Certificate, *, is_ca: bool) -> rsa.RSAPublicKey:
    try:
        key = cert.public_key()
        if not isinstance(key, rsa.RSAPublicKey) or not has_lab_rsa_profile(key):
            raise CertificateError("Unexpected certificate key profile.")
        if cert.version != x509.Version.v3 or cert.signature_algorithm_oid != SIGNATURE:
            raise CertificateError("Unexpected X.509 version or signature algorithm.")
        extensions = cert.extensions
        constraints = extensions.get_extension_for_class(x509.BasicConstraints)
        usage = extensions.get_extension_for_class(x509.KeyUsage)
        ski = extensions.get_extension_for_class(x509.SubjectKeyIdentifier)
        aki = extensions.get_extension_for_class(x509.AuthorityKeyIdentifier)
        issuer_ski = issuer.extensions.get_extension_for_class(x509.SubjectKeyIdentifier).value.digest
        known_critical = {ExtensionOID.BASIC_CONSTRAINTS, ExtensionOID.KEY_USAGE}
        if (
            not constraints.critical
            or constraints.value != x509.BasicConstraints(ca=is_ca, path_length=0 if is_ca else None)
            or not usage.critical
            or usage.value != _usage(is_ca)
            or ski.value != x509.SubjectKeyIdentifier.from_public_key(key)
            or aki.value != x509.AuthorityKeyIdentifier(issuer_ski, None, None)
            or any(extension.critical and extension.oid not in known_critical for extension in extensions)
        ):
            raise CertificateError("Unexpected certificate extensions.")
        cert.verify_directly_issued_by(issuer)
    except (x509.ExtensionNotFound, x509.DuplicateExtension, InvalidSignature, ValueError, UnsupportedAlgorithm) as error:
        raise CertificateError("Invalid certificate signature, issuer or extensions.") from error
    return key


def _check_dates(cert: x509.Certificate, now: datetime) -> None:
    if now < cert.not_valid_before_utc:
        raise CertificateError("Certificate is not yet valid.")
    if now > cert.not_valid_after_utc:
        raise ExpiredCertificate("Certificate has expired.")


def validate_root(cert: x509.Certificate, *, now: datetime | None = None) -> None:
    if cert.subject != subject_name(ROOT_NAME):
        raise CertificateError("Unexpected Controller identity.")
    _check_profile(cert, cert, is_ca=True)
    _check_dates(cert, now or datetime.now(timezone.utc))


def validate_agent(
    cert: x509.Certificate, root: x509.Certificate, identity: str, *, now: datetime | None = None
) -> rsa.RSAPublicKey:
    current = now or datetime.now(timezone.utc)
    validate_root(root, now=current)
    if identity not in AGENT_NAMES or cert.subject != subject_name(identity):
        raise CertificateError("Unexpected Agent identity.")
    key = _check_profile(cert, root, is_ca=False)
    _check_dates(cert, current)
    return key


def require_matching_key(cert: x509.Certificate, key: rsa.RSAPrivateKey) -> None:
    public = cert.public_key()
    if not isinstance(public, rsa.RSAPublicKey) or public.public_numbers() != key.public_key().public_numbers():
        raise CertificateError("Certificate does not match the local private key.")


def public_details(cert: x509.Certificate) -> dict[str, str]:
    return {
        "subject": cert.subject.rfc4514_string(),
        "issuer": cert.issuer.rfc4514_string(),
        "serial": format(cert.serial_number, "x"),
        "not_before": cert.not_valid_before_utc.isoformat(),
        "not_after": cert.not_valid_after_utc.isoformat(),
        "sha256": cert.fingerprint(hashes.SHA256()).hex(),
    }
