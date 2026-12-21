# Copyright 2017 CodiLime
# Modified by Alec Akin (rainmana) for the Veles fork.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import argparse
import collections
from datetime import datetime, timedelta, timezone
from enum import Enum
import hashlib
import hmac
import ipaddress
import os
import ssl

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa


class UrlScheme(Enum):
    UNIX_SCHEME = 'veles+unix'
    TCP_SCHEME = 'veles'
    SSL_SCHEME = 'veles+ssl'


def prepare_auth_key(key):
    return bytes(bytearray.fromhex(key) + b'\x00' * (64 - len(key)//2))


def get_client_argparse():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        'server_url',
        help='server URL in form of: veles[+ssl|+unix]://auth_key[:cert-'
             'fingerprint]@([host]:port|path) '
             '\nThere are 3 supported schemas: veles - TCP socket, '
             'veles+ssl - SSL socket '
             'veles+unix - UNIX socket (not available on Windows)')
    return parser


def get_logging_argparse():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument(
        '--log-level', default='INFO',
        help='set log level to one of CRITICAL, ERROR, WARNING, INFO or DEBUG',
        choices=['CRITICAL', 'ERROR', 'WARNING', 'INFO', 'DEBUG'])
    return parser


Url = collections.namedtuple('Url', ['scheme', 'auth_key', 'fingerprint',
                                     'host', 'port', 'path'])


def parse_url(url):
    scheme, url = url.split('://', 1)
    scheme = UrlScheme(scheme.lower())
    auth, loc = url.split('@', 1)
    auth = auth.split(':', 1)
    auth_key = auth[0]
    if len(auth) == 1:
        fingerprint = None
    else:
        fingerprint = auth[1].replace(':', '').lower()
    if scheme == UrlScheme.UNIX_SCHEME:
        path = loc
        host, port = None, None
    else:
        path = None
        host, _, port = loc.rpartition(':')
        port = int(port)
    return Url(scheme, auth_key, fingerprint, host, port, path)


def generate_ssl_cert(cert_path, key_path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, 'Veles')])
    now = datetime.now(timezone.utc)
    local = x509.SubjectAlternativeName([
        x509.DNSName('localhost'),
        x509.IPAddress(ipaddress.ip_address('127.0.0.1')),
        x509.IPAddress(ipaddress.ip_address('::1')),
    ])
    cert = (x509.CertificateBuilder()
            .subject_name(name).issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5))
            .not_valid_after(now + timedelta(days=3650))
            .add_extension(local, critical=False)
            .sign(key, hashes.SHA256()))
    # Never silently replace an existing identity, even on a partial setup.
    with open(key_path, 'xb', opener=lambda p, flags: os.open(p, flags, 0o600)) as f:
        f.write(key.private_bytes(serialization.Encoding.PEM,
                                  serialization.PrivateFormat.PKCS8,
                                  serialization.NoEncryption()))
    with open(cert_path, 'xb') as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))


def pinned_client_context():
    # Veles uses the exact SHA-256 pin in the URL as its trust anchor.
    # Both clients must validate it before transmitting the authentication key.
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def validate_cert(cert, fingerprint):
    remote_fingerprint = hashlib.sha256(cert).hexdigest()
    if not fingerprint or not hmac.compare_digest(fingerprint, remote_fingerprint):
        raise ValueError(
            'Certificate fingerprint mismatch! '
            'expected: {}, got: {}'.format(fingerprint, remote_fingerprint))
