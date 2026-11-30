class LabError(Exception):
    """An expected failure with a diagnostic safe for the local log."""


class CertificateError(LabError):
    pass


class ExpiredCertificate(CertificateError):
    pass


class StorageError(LabError):
    pass


class ProtocolError(LabError):
    pass


class SessionKeyError(ProtocolError):
    pass


class TransportError(ProtocolError):
    pass
