#!/usr/bin/env python3
"""Audit public own-app attestation chains. Never accepts private keys/tokens."""
import argparse
import base64
from datetime import datetime, timezone
import json
from pathlib import Path
import urllib.request
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa, ec, padding


def elements(data):
    pos, result = 0, []
    while pos < len(data):
        first = data[pos]
        pos += 1
        tag = first & 31
        if tag == 31:
            tag = 0
            while True:
                value = data[pos]
                pos += 1
                tag = (tag << 7) | (value & 127)
                if not value & 128:
                    break
        length = data[pos]
        pos += 1
        if length & 128:
            size = length & 127
            assert 0 < size <= 4, 'Invalid DER length'
            length = int.from_bytes(data[pos:pos + size], 'big')
            pos += size
        value = data[pos:pos + length]
        assert len(value) == length, 'Truncated DER'
        pos += length
        result.append((first >> 6, tag, value))
    return result


def primitive(explicit):
    values = elements(explicit)
    assert len(values) == 1, 'Expected one explicit primitive'
    return values[0][2]


def int_value(data):
    return int.from_bytes(data, 'big', signed=False)


def key_spki(certificate):
    return certificate.public_key().public_bytes(serialization.Encoding.DER,
                                                serialization.PublicFormat.SubjectPublicKeyInfo)


def app_id(explicit):
    sequence = elements(primitive(explicit))
    assert len(sequence) == 1 and sequence[0][1] == 16
    parts = elements(sequence[0][2])
    assert len(parts) == 2 and parts[0][1] == 17 and parts[1][1] == 17
    packages = []
    for _, tag, value in elements(parts[0][2]):
        assert tag == 16
        name, version = elements(value)
        assert name[1] == 4 and version[1] == 2
        packages.append({'package': name[2].decode('utf-8'), 'version_code': int_value(version[2])})
    digests = []
    for _, tag, value in elements(parts[1][2]):
        assert tag == 4
        digests.append(value.hex())
    return {'packages': packages, 'signer_certificate_sha256': sorted(digests)}


def audit_test(test, roots, revoked, expected_cert, now):
    assert test['status'] == 'CRYPTO_PASS_CHAIN_AUDIT_PENDING', test.get('failure_classes')
    assert test['cleanup'] == 'OWN_ALIAS_REMOVED', test.get('cleanup')
    assert test['sign_verify'] is True
    assert test['key_security_level'] == 1 and test['inside_secure_hardware'] is True
    challenge = base64.b64decode(test['challenge_base64'], validate=True)
    assert len(challenge) == 32
    certificates = [x509.load_der_x509_certificate(base64.b64decode(value, validate=True))
                    for value in test['certificates_der_base64']]
    assert len(certificates) == test['certificate_count'] >= 2
    details = []
    for index, certificate in enumerate(certificates):
        issuer = certificates[min(index + 1, len(certificates) - 1)]
        assert certificate.issuer == issuer.subject, 'Issuer mismatch'
        key = issuer.public_key()
        if isinstance(key, rsa.RSAPublicKey):
            parameters = certificate.signature_algorithm_parameters
            assert isinstance(parameters, (padding.PKCS1v15, padding.PSS)), 'Unexpected RSA signature parameters'
            key.verify(certificate.signature, certificate.tbs_certificate_bytes,
                       parameters, certificate.signature_hash_algorithm)
        elif isinstance(key, ec.EllipticCurvePublicKey):
            key.verify(certificate.signature, certificate.tbs_certificate_bytes,
                       ec.ECDSA(certificate.signature_hash_algorithm))
        else:
            raise ValueError('Unsupported public signing key')
        details.append({'index': index, 'signature_verified': True,
                        'not_before': certificate.not_valid_before_utc.isoformat(),
                        'not_after': certificate.not_valid_after_utc.isoformat(),
                        'valid_at_audit_time': certificate.not_valid_before_utc <= now <= certificate.not_valid_after_utc})
    oid = x509.ObjectIdentifier('1.3.6.1.4.1.11129.2.1.17')
    extension_candidates = []
    for index in range(len(certificates) - 1, -1, -1):
        try:
            extension_candidates.append((index, certificates[index].extensions.get_extension_for_oid(oid).value.value))
        except x509.ExtensionNotFound:
            pass
    assert extension_candidates, 'Missing actual attestation extension'
    index, extension = extension_candidates[0]
    fields = elements(elements(extension)[0][2])
    assert len(fields) == 8
    software = {tag: value for cls, tag, value in elements(fields[6][2])}
    hardware = {tag: value for cls, tag, value in elements(fields[7][2])}
    assert fields[4][2] == challenge, 'Challenge mismatch'
    app_values = [values[709] for values in (software, hardware) if 709 in values]
    assert len(app_values) == 1, 'Missing or duplicated attestationApplicationId'
    application = app_id(app_values[0])
    assert application['packages'] == [{'package': 'com.portkit.attestationprobe', 'version_code': 1}], application
    assert application['signer_certificate_sha256'] == [expected_cert], application
    root_key_match = any(key_spki(x509.load_pem_x509_certificate(root.encode())) == key_spki(certificates[-1])
                         for root in roots)
    assert root_key_match, 'Root public key is not among Google published roots'
    revoked_indexes = [index for index, certificate in enumerate(certificates)
                       if format(certificate.serial_number, 'x').lower() in revoked]
    assert not revoked_indexes, 'A chain certificate has a published revocation entry'
    root_of_trust = None
    if 704 in hardware:
        root = elements(elements(hardware[704])[0][2])
        root_of_trust = {'device_locked': root[1][2] != b'\x00',
                         'verified_boot_state': int_value(root[2][2])}
    return {
        'algorithm': test['algorithm'], 'key_security_level': test['key_security_level'],
        'sign_verify': True, 'own_alias_removed': True, 'certificates': details,
        'chain_signatures_verified': True, 'challenge_matches': True,
        'attestation_application_id': application, 'own_application_binding_matches': True,
        'google_root_public_key_matches': root_key_match, 'revoked_certificate_indexes': revoked_indexes,
        'attestation_extension_certificate_index': index,
        'attestation_version': int_value(fields[0][2]), 'attestation_security_level': int_value(fields[1][2]),
        'keymaster_version': int_value(fields[2][2]), 'keymaster_security_level': int_value(fields[3][2]),
        'os_version': int_value(primitive(hardware[705])) if 705 in hardware else None,
        'os_patch_level': int_value(primitive(hardware[706])) if 706 in hardware else None,
        'root_of_trust': root_of_trust,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    parser.add_argument('receipt', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    report = json.loads(args.report.read_text(encoding='utf-8-sig'))
    receipt = json.loads(args.receipt.read_text(encoding='utf-8-sig'))
    assert report['package'] == receipt['package'] == 'com.portkit.attestationprobe'
    assert report['status'] == 'COMPLETE' and report['cleanup_complete'] is True
    assert report['uid'] >= 10000, 'Not an ordinary app UID'
    assert sorted(test['algorithm'] for test in report['tests']) == ['EC', 'RSA']
    with urllib.request.urlopen('https://android.googleapis.com/attestation/root', timeout=15) as response:
        roots = json.load(response)
    with urllib.request.urlopen('https://android.googleapis.com/attestation/status', timeout=15) as response:
        revoked = json.load(response)['entries']
    now = datetime.now(timezone.utc)
    results = [audit_test(test, roots, revoked, receipt['apk_signer_certificate_sha256'], now)
               for test in report['tests']]
    output = {
        'audit_utc': now.isoformat(), 'source': args.report.name,
        'status': 'PUBLIC_DIAGNOSTIC_CHAIN_CRYPTO_AND_APP_BINDING_PASS',
        'tests': results,
        'limits': 'Own app keys only, not Google Play request keys/tokens. No Play Integrity verdict; root validity handling requires official Google policy. Not full PKIX or device certification.',
        'official_root_policy': 'https://developer.android.com/privacy-and-security/security-key-attestation',
    }
    args.output.write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()
