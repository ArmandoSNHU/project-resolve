"""Project-only TLS foundation. Dry run by default; never modifies host trust."""
import selection
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import socket
import ssl
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OPENSSL_VERSION = '3.5.5'
FILES = ('ca.key', 'ca.crt', 'server.key', 'server.crt', 'server.csr', 'request.cnf', 'leaf.cnf')


def certificate_dir():
    target = ROOT / 'certs' / 'resolve'
    # Resolve every component to reject symlinks/junctions, including the parent.
    if target.resolve() != target.absolute():
        raise ValueError('Certificate path must not contain links')
    return target


def openssl(*args):
    # Windows PowerShell profiles can prepend a different Conda OpenSSL.
    binary = str(Path(os.environ.get('ProgramFiles', 'C:/Program Files'))/'Git/mingw64/bin/openssl.exe') if os.name == 'nt' else shutil.which('openssl')
    if not binary:
        raise ValueError('OpenSSL unavailable')
    result = subprocess.run([binary, *map(str, args)], capture_output=True, timeout=30)
    if result.returncode:
        raise ValueError('OpenSSL verification or generation failed; raw output withheld')
    return result.stdout


def check_tools():
    version = openssl('version').decode().split()
    if len(version) < 2 or version[1] != OPENSSL_VERSION:
        raise ValueError('Expected OpenSSL ' + OPENSSL_VERSION)
    return OPENSSL_VERSION


def generate():
    if os.name == 'nt' and sys.version_info < (3, 12, 4):
        raise ValueError('Windows certificate generation requires Python 3.12.4 or newer for protected directory ACLs')
    target = certificate_dir()
    if target.exists():
        raise ValueError('Existing certificate directory preserved; inspect it before recovery')
    check_tools()
    target.parent.mkdir(exist_ok=True)
    # Run actual generation as the local Docker operator: Windows 0700 grants
    # access to the creating identity, SYSTEM and Administrators only.
    target.mkdir(mode=0o700)
    created = target.stat()
    try:
        (target/'request.cnf').write_text('[req]\nprompt=no\ndistinguished_name=dn\n[dn]\nCN=localhost\n', encoding='ascii')
        (target/'leaf.cnf').write_text('basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:localhost,IP:127.0.0.1\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\n', encoding='ascii')
        openssl('req', '-x509', '-newkey', 'rsa:3072', '-noenc', '-sha256', '-days', '365',
                '-config', target/'request.cnf', '-subj', '/CN=Project Resolve Local CA',
                '-addext', 'basicConstraints=critical,CA:TRUE,pathlen:0',
                '-addext', 'keyUsage=critical,keyCertSign,cRLSign',
                '-keyout', target/'ca.key', '-out', target/'ca.crt')
        openssl('req', '-new', '-newkey', 'rsa:3072', '-noenc', '-sha256',
                '-config', target/'request.cnf', '-keyout', target/'server.key', '-out', target/'server.csr')
        openssl('x509', '-req', '-in', target/'server.csr', '-CA', target/'ca.crt', '-CAkey', target/'ca.key',
                '-set_serial', '0x'+os.urandom(16).hex(), '-days', '90', '-sha256',
                '-extfile', target/'leaf.cnf', '-out', target/'server.crt')
        for name in ('ca.key', 'server.key'):
            os.chmod(target/name, 0o600)
        verify_files()
        for name in ('server.csr', 'request.cnf', 'leaf.cnf'):
            (target/name).unlink()
    except Exception:
        # Never clean a path if the original directory was moved/replaced.
        # The project and its parent directories must be trusted local storage.
        try:
            current = certificate_dir().stat()
            same = (current.st_dev, current.st_ino) == (created.st_dev, created.st_ino)
        except (OSError, ValueError):
            same = False
        if same:
            for name in FILES:
                (target/name).unlink(missing_ok=True)
            target.rmdir()
        raise
    return {'generated': True, 'directory': 'certs/resolve', 'host_trust_changed': False}


def verify_files(hostname='localhost'):
    target = certificate_dir()
    for name in ('ca.crt', 'ca.key', 'server.crt', 'server.key'):
        path = target/name
        if not path.is_file() or path.resolve() != path.absolute():
            raise ValueError('Missing certificate material or linked file')
    check_tools()
    openssl('verify', '-CAfile', target/'ca.crt', '-purpose', 'sslserver', '-verify_hostname', hostname, target/'server.crt')
    openssl('verify', '-CAfile', target/'ca.crt', '-purpose', 'sslserver', '-verify_ip', '127.0.0.1', target/'server.crt')
    for stem in ('ca', 'server'):
        openssl('x509', '-in', target/(stem+'.crt'), '-checkend', '86400', '-noout')
        pub = openssl('x509', '-in', target/(stem+'.crt'), '-pubkey', '-noout')
        key = openssl('pkey', '-in', target/(stem+'.key'), '-pubout')
        if pub != key:
            raise ValueError('Certificate/private key mismatch')
    der = ssl.PEM_cert_to_DER_cert((target/'ca.crt').read_text())
    return {'valid': True, 'ca_sha256': hashlib.sha256(der).hexdigest(), 'host_trust_changed': False}


def compose_command(overlay, *args):
    endpoint = 'npipe:////./pipe/docker_engine' if os.name == 'nt' else 'unix:///var/run/docker.sock'
    cmd = ['docker', '--host', endpoint, 'compose', '--project-name', 'project-resolve', '--project-directory', str(ROOT), '-f', str(ROOT/'compose.yaml')]
    if overlay:
        cmd += ['-f', str(ROOT/'compose.tls.yaml')]
    return [*cmd, *args]


def run_compose(overlay, *args):
    selection.guard_legacy(args)
    environment = {k:v for k,v in os.environ.items() if not k.upper().startswith('DOCKER_')}
    result = subprocess.run(compose_command(overlay, *args), cwd=ROOT, env=environment, capture_output=True, timeout=120)
    if result.returncode:
        raise ValueError('Project TLS Compose operation failed; raw output withheld')


def check_port():
    with socket.socket() as probe:
        try:
            probe.bind(('127.0.0.1', 8443))
        except OSError:
            raise ValueError('Port 8443 occupied; no service was changed') from None


def handshake(context, hostname):
    with socket.create_connection(('127.0.0.1', 8443), timeout=5) as conn:
        with context.wrap_socket(conn, server_hostname=hostname) as secured:
            return secured.version()


def verify_live():
    metadata = verify_files()
    context = ssl.create_default_context(cafile=str(certificate_dir()/'ca.crt'))
    version = handshake(context, 'localhost')
    for hostname, ctx in [('external.example', context), ('localhost', ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT))]:
        try:
            handshake(ctx, hostname)
        except ssl.SSLCertVerificationError:
            pass
        else:
            raise ValueError('Negative TLS control unexpectedly succeeded')
    for endpoint, expected in [('/health/live', 'alive'), ('/health/ready', 'ready')]:
        conn = http.client.HTTPSConnection('localhost', 8443, context=context, timeout=10)
        try:
            conn.request('GET', endpoint)
            response = conn.getresponse()
            if response.status != 200 or json.loads(response.read())['status'] != expected:
                raise ValueError('HTTPS application health check failed')
        finally:
            conn.close()
    return {**metadata, 'https_live': True, 'tls_protocol': version, 'health_checks': 2,
            'wrong_hostname_rejected': True, 'untrusted_ca_rejected': True}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['generate','enable','disable','verify'], nargs='?', default='generate')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--check-tools', action='store_true')
    args = parser.parse_args(argv)
    try:
        if args.check_tools:
            print('OpenSSL '+check_tools()+' verified; no trust or certificate changes')
            return 0
        if not args.run:
            print(json.dumps({'dry_run': True, 'action': args.action, 'project': 'project-resolve', 'host_trust_changed': False}))
            return 0
        if args.action == 'generate':
            result = generate()
        elif args.action == 'enable':
            verify_files(); check_port()
            run_compose(True, 'config', '--quiet')
            run_compose(True, 'up', '-d', '--no-deps', '--no-build', 'web')
            result = {'https_enabled': True, 'url': 'https://localhost:8443', 'host_trust_changed': False}
        elif args.action == 'disable':
            run_compose(False, 'up', '-d', '--no-deps', '--no-build', 'web')
            result = {'https_enabled': False, 'certificates_preserved': True}
        else:
            result = verify_live()
        print(json.dumps(result))
        return 0
    except (ValueError, OSError, subprocess.SubprocessError):
        print('TLS operation failed; inspect tool version, certificate files, port availability and project service health. Raw output withheld.')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
