"""Controlled, in-memory protocol contract checks plus legitimate loopback exchanges."""
import secrets
from collections import Counter
from datetime import datetime, timedelta, timezone

from fixtures import CASES, VERSIONS, csv_writer, peers, pki
from performance import dialogue
from cryptography import x509
from cryptography.hazmat.primitives.serialization import Encoding
from common import certificates, protocol, storage
from common.crypto_utils import generate_key, public_key_fingerprint
from common.errors import LabError, ProtocolError
from common.protocol import decode_binary, encode_binary
from v1 import session as legacy
from v2 import authentication, protocol as secure, provisioning

COLUMNS = ("experiment", "version", "trial", "scenario", "expected", "observed", "count", "unit")


def observe(action):
    try:
        action()
        return "aceite"
    except LabError:
        return "rejeitado"


def modified(fields):
    wire = bytearray(decode_binary(fields["ciphertext"], 32784))
    wire[-1] ^= 1
    return {**fields, "ciphertext": encode_binary(bytes(wire))}


def run(target, runtime):
    ca, root, keys, leaves = pki()
    foreign_ca = generate_key()
    foreign = certificates.create_root(foreign_ca)
    with target.open("x", encoding="utf-8", newline="") as file:
        writer = csv_writer(file, COLUMNS)
        for trial in range(1, 4):
            for version in (VERSIONS if trial % 2 else VERSIONS[::-1]):
                gcm = version == "V2"

                def add(experiment, scenario, expected, observed, count=1, unit="eventos"):
                    writer.writerow(dict(zip(COLUMNS, (experiment, version, trial, scenario, expected, observed, count, unit), strict=True)))

                verified = dialogue(version, CASES)
                add("E01", "bytes recuperados nos dois sentidos", "14/14", f"{2 * len(verified)}/14", 2 * len(verified), "mensagens")

                a, b = peers(version)
                sample = "0123456789ABCDEF" * 8
                first, second = a.seal(sample), a.seal(sample)
                raw = decode_binary(first["ciphertext"], 32784)
                blocks = [raw[index:index+16] for index in range(0, 128, 16)]
                repeated = sum(count - 1 for count in Counter(blocks).values())
                add("E02", "blocos duplicados entre oito blocos de dados", "0" if gcm else "7", str(repeated), repeated, "blocos")
                add("E02", "igualdade do texto cifrado em dois registos", "diferente" if gcm else "igual",
                    "igual" if first["ciphertext"] == second["ciphertext"] else "diferente")
                add("E02", "tamanho do frame", "medir", str(len(a.encode(first)) + 4), len(a.encode(first)) + 4, "B")

                outcomes = Counter()
                for _ in range(32):
                    a, b = peers(version)
                    fields = a.seal("validação local")
                    try:
                        restored = b.open(modified(fields))
                        outcomes["recuperada corretamente" if restored == "validação local" else "texto alterado entregue"] += 1
                    except ProtocolError as error:
                        if gcm:
                            outcomes["rejeição criptográfica"] += 1
                        elif isinstance(error.__cause__, UnicodeDecodeError):
                            outcomes["erro de formato UTF-8"] += 1
                        else:
                            outcomes["erro de padding"] += 1
                categories = ("recuperada corretamente", "texto alterado entregue", "rejeição criptográfica",
                              "erro de formato UTF-8", "erro de padding")
                for category in categories:
                    add("E03", category + " em 32 vetores alterados", "sem entrega V2" if gcm else "medir sem inferir integridade",
                        str(outcomes[category]), outcomes[category], "vetores")
                a, b = peers(version)
                fields = a.seal("controlo")
                add("E03", "sessão no cabeçalho incorreta", "rejeitado", observe(lambda: b.open({**fields, "session": "0" * 32})))
                add("E03", "encerramento após alteração", "fora do ensaio local", "não medido", 0)

                a, b = peers(version)
                frame = a.seal("texto de teste")
                b.open(frame)
                replay = observe(lambda: b.open(frame))
                add("E04", "segunda entrega do mesmo registo local", "rejeitado" if gcm else "aceite", replay)
                add("E04", "contador de receção após repetição", "1" if gcm else "inexistente",
                    str(b.state.inbound.sequence) if gcm else "inexistente")
                add("E04", "reação TCP a repetição", "fora do ensaio local", "não medida", 0)

                for role, own, leaf in zip(("Agent1", "Agent2"), keys, leaves, strict=True):
                    add("E05", f"{role}: certificado público válido", "aceite",
                        observe(lambda: certificates.validate_agent(leaf, root, role)))
                    context = secrets.token_bytes(64)
                    if gcm:
                        proof = authentication.sign(own, role, context)
                        add("E05", f"{role}: assinatura PSS válida", "aceite",
                            observe(lambda: authentication.verify(own.public_key(), role, context, proof)))
                        add("E05", f"{role}: comprovação ausente no verificador", "rejeitado",
                            observe(lambda: authentication.verify(own.public_key(), role, context, b"")))
                    else:
                        condition = "sem assinatura de sessão; gera segredo" if role == "Agent1" else "sem assinatura de sessão; recupera envelope RSA"
                        add("E05", role + ": condição observada no fluxo", "validação X.509 sem PSS", condition)
                add("E05", "sessão completa com identidade simulada sem chave privada", "não exercitada",
                    "não medida; comparação do verificador e do fluxo", 0)

                authorized = generate_key()
                second_key = generate_key()
                for scenario, identity, who, expected in (
                    ("legítimo", "Agent1", authorized, "aceite"),
                    ("identificador fora da lista", "Agent3", authorized, "rejeitado"),
                    ("substituição após associação", "Agent1", second_key, "rejeitado"),
                ):
                    directory = runtime / f"reg-{version}-{trial}"
                    directory.mkdir(exist_ok=True)
                    if gcm:
                        provisioning.authorize(directory, "Agent1", public_key_fingerprint(authorized.public_key()))
                    def register():
                        pin = provisioning.required_fingerprint(directory, identity) if gcm else None
                        storage.register_certificate(directory, identity, certificates.create_csr(identity, who), ca, root, required_fingerprint=pin)
                    add("E06", scenario, expected, observe(register))
                directory = runtime / f"first-{version}-{trial}"
                directory.mkdir()
                if gcm:
                    provisioning.authorize(directory, "Agent1", public_key_fingerprint(authorized.public_key()))
                first_pin = provisioning.required_fingerprint(directory, "Agent1") if gcm else None
                add("E06", "primeiro CSR válido de Agent1 com chave fora do provisionamento", "rejeitado" if gcm else "aceite",
                    observe(lambda: storage.register_certificate(
                        directory, "Agent1", certificates.create_csr("Agent1", second_key), ca, root, required_fingerprint=first_pin)))

                expired = certificates.issue_agent("Agent1", keys[0].public_key(), root, ca,
                                                   now=datetime.now(timezone.utc) - timedelta(days=366))
                corrupted = bytearray(leaves[0].public_bytes(Encoding.DER))
                corrupted[-1] ^= 1
                for label, cert, trust, identity, expectation in (
                    ("legítimo", leaves[0], root, "Agent1", "aceite"),
                    ("CA desconhecida", leaves[0], foreign, "Agent1", "rejeitado"),
                    ("expirado", expired, root, "Agent1", "rejeitado"),
                    ("assinatura adulterada", x509.load_der_x509_certificate(bytes(corrupted)), root, "Agent1", "rejeitado"),
                    ("identidade inesperada", leaves[0], root, "Agent2", "rejeitado"),
                ):
                    add("E07", label, expectation, observe(lambda: certificates.validate_agent(cert, trust, identity)))

                a, b = peers(version)
                other_a, other_b = peers(version)
                fields = a.seal("separação")
                fresh = other_a.seal("separação")
                add("E08", "registo de outra sessão no receptor", "rejeitado", observe(lambda: other_b.open(fields)))
                add("E08", "cifragem nativa de duas sessões", "distinta", "distinta" if fields["ciphertext"] != fresh["ciphertext"] else "igual")
                if gcm:
                    wrong_direction = {**fields, "source": "Agent2", "destination": "Agent1"}
                    add("E08", "direção inválida", "rejeitado", observe(lambda: b.open(wrong_direction)))
                    add("E08", "sequência inesperada", "rejeitado", observe(lambda: b.open({**fields, "sequence": 1})))
                else:
                    add("E08", "direção e sequência protegidas", "inexistentes", "inexistentes")

                a, b = peers(version)
                if gcm:
                    close = a.state.outbound.seal("CLOSE")
                    add("E09", "controlo alterado no verificador", "rejeitado",
                        observe(lambda: b.state.inbound.open(secure.Message("CLOSE", modified(close)))))
                    add("E09", "controlo legítimo no verificador", "aceite",
                        observe(lambda: b.state.inbound.open(secure.Message("CLOSE", close))))
                else:
                    close = protocol.encode_message("DISCONNECT", {"session": a.sid})
                    add("E09", "controlo legítimo no codec", "aceite", observe(lambda: protocol.decode_message(close)))
                    add("E09", "controlo inválido no codec", "rejeitado",
                        observe(lambda: protocol.decode_message(b'{"version":1,"type":"DISCONNECT","session":"x"}')))
                    add("E09", "autenticação do controlo", "ausente", "ausente")

                frame1 = protocol.encode_message("REGISTER_REQUEST", {"agent_id": "Agent1", "csr": "AA=="})
                frame2 = secure.canonical({"version": 2, "type": "REGISTER_REQUEST", "agent_id": "Agent1", "csr": "AA=="})
                decoder = secure.decode if gcm else protocol.decode_message
                add("E10", "versão própria", "aceite", observe(lambda: decoder(frame2 if gcm else frame1)))
                add("E10", "versão incompatível no codec", "rejeitado", observe(lambda: decoder(frame1 if gcm else frame2)))
                if gcm:
                    challenge = secrets.token_bytes(32)
                    alternate = secrets.token_bytes(32)
                    proof = authentication.sign(keys[0], "Agent1", challenge)
                    add("E10", "contexto de negociação diferente", "rejeitado",
                        observe(lambda: authentication.verify(keys[0].public_key(), "Agent1", alternate, proof)))

                recipient = generate_key()
                known = secrets.token_bytes(32 if gcm else 16)
                context = secrets.token_bytes(64)
                envelope = (authentication.wrap_master(recipient.public_key(), context, known) if gcm
                            else legacy.wrap_key(known, recipient.public_key()))
                recovered = authentication.unwrap_master(recipient, context, envelope) if gcm else legacy.unwrap_key(envelope, recipient)
                add("E11", "recuperação tardia da fixture pelo titular RSA", "igual",
                    "igual" if secrets.compare_digest(recovered, known) else "diferente")
            file.flush()
