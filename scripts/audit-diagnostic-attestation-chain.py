"""External audit of public diagnostic certificates; no private keys accepted."""
import base64
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
import urllib.request
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, ec, padding

def elements(data):
    pos = 0
    result = []
    while pos < len(data):
        first = data[pos]
        pos += 1
        tag = first & 31
        if tag == 31:
            tag = 0
            while True:
                n = data[pos]
                pos += 1
                tag = (tag << 7) | (n & 127)
                if not n & 128:
                    break
        n = data[pos]
        pos += 1
        if n & 128:
            size = n & 127
            assert size > 0, 'Indefinite DER length'
            n = int.from_bytes(data[pos:pos+size], 'big')
            pos += size
        value = data[pos:pos+n]
        assert len(value) == n, 'Truncated DER'
        pos += n
        result.append((first >> 6, tag, value))
    return result

source = Path(sys.argv[1])
out = Path(sys.argv[2])
text = source.read_text(encoding='utf-8-sig')
certs = [x509.load_der_x509_certificate(base64.b64decode(value))
         for index, value in re.findall(r'PORTKIT_CERT_DER_(\d+)=(\S+)', text)]
assert len(certs) >= 2
challenge = base64.b64decode(re.search(r'PORTKIT_CHALLENGE=(\S+)', text).group(1))
now = datetime.now(timezone.utc)
details = []
for index, certificate in enumerate(certs):
    issuer = certs[min(index+1, len(certs)-1)]
    assert certificate.issuer == issuer.subject, 'Issuer chain mismatch'
    key = issuer.public_key()
    if isinstance(key, rsa.RSAPublicKey):
        key.verify(certificate.signature, certificate.tbs_certificate_bytes,
                   padding.PKCS1v15(), certificate.signature_hash_algorithm)
    elif isinstance(key, ec.EllipticCurvePublicKey):
        key.verify(certificate.signature, certificate.tbs_certificate_bytes,
                   ec.ECDSA(certificate.signature_hash_algorithm))
    else:
        raise ValueError('Unsupported signing key')
    details.append({'index': index, 'signature_verified': True,
                    'not_before': certificate.not_valid_before_utc.isoformat(),
                    'not_after': certificate.not_valid_after_utc.isoformat(),
                    'valid_at_audit_time': certificate.not_valid_before_utc <= now <= certificate.not_valid_after_utc})
with urllib.request.urlopen('https://android.googleapis.com/attestation/root', timeout=15) as response:
    roots = json.load(response)
with urllib.request.urlopen('https://android.googleapis.com/attestation/status', timeout=15) as response:
    revoked = json.load(response)['entries']
spki = lambda c: c.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
root_key_matches = any(spki(x509.load_pem_x509_certificate(value.encode())) == spki(certs[-1]) for value in roots)
revoked_matches = [index for index, c in enumerate(certs) if format(c.serial_number, 'x').lower() in revoked]
oid = x509.ObjectIdentifier('1.3.6.1.4.1.11129.2.1.17')
extension_candidates = []
for index in range(len(certs)-1, -1, -1):
    try:
        extension_candidates.append((index, certs[index].extensions.get_extension_for_oid(oid).value.value))
    except x509.ExtensionNotFound:
        pass
assert extension_candidates
index, extension = extension_candidates[0]
description = elements(elements(extension)[0][2])
integer = lambda v: int.from_bytes(v, 'big')
tee = {tag: value for cls, tag, value in elements(description[7][2])}
root = elements(elements(tee[704])[0][2]) if 704 in tee else None
report = {'source': source.name, 'audit_utc': now.isoformat(), 'chain_signatures_verified': True,
          'certificates': details, 'google_root_public_key_matches': root_key_matches,
          'revoked_certificate_indexes': revoked_matches, 'attestation_extension_certificate_index': index,
          'challenge_matches': description[4][2] == challenge,
          'attestation_version': integer(description[0][2]), 'attestation_security_level': integer(description[1][2]),
          'keymaster_version': integer(description[2][2]), 'keymaster_security_level': integer(description[3][2]),
          'os_version': integer(elements(tee[705])[0][2]) if 705 in tee else None,
          'os_patch_level': integer(elements(tee[706])[0][2]) if 706 in tee else None,
          'root_of_trust': {'device_locked': root[1][2] != b'\x00', 'verified_boot_state': integer(root[2][2])} if root else None,
          'limits': 'Diagnostic shell key only, not the Google Play request key/token. Legacy Google root expiry exception requires separate policy. Not a Play Integrity verdict or full PKIX validation.'}
out.write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
