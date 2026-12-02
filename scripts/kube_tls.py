"""Separate Kubernetes leaf under the retained project CA; no host trust changes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tls

ROOT=Path(__file__).resolve().parents[1]

def folder():
    path=ROOT/'certs/kubernetes'
    if path.resolve()!=path.absolute():raise ValueError('Linked certificate directory refused')
    return path

def verify():
    target=folder();ca=tls.certificate_dir()/'ca.crt'
    for name in ('server.crt','server.key'):
        path=target/name
        if not path.is_file() or path.resolve()!=path.absolute():raise ValueError('Missing or linked Kubernetes leaf')
    tls.verify_files()
    tls.openssl('verify','-CAfile',ca,'-purpose','sslserver','-verify_hostname','localhost',target/'server.crt')
    tls.openssl('verify','-CAfile',ca,'-purpose','sslserver','-verify_ip','127.0.0.1',target/'server.crt')
    tls.openssl('x509','-in',target/'server.crt','-checkend','86400','-noout')
    if tls.openssl('x509','-in',target/'server.crt','-pubkey','-noout')!=tls.openssl('pkey','-in',target/'server.key','-pubout'):raise ValueError('Leaf key mismatch')
    if (target/'server.key').read_bytes()==(tls.certificate_dir()/'server.key').read_bytes():raise ValueError('Compose leaf reused')
    return {'kubernetes_leaf_valid':True,'host_trust_changed':False}

def generate():
    target=folder()
    if target.exists():return verify()
    if os.name=='nt' and sys.version_info<(3,12,4):raise ValueError('Protected generation requires newer Python')
    tls.verify_files();ca=tls.certificate_dir()
    before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ca.iterdir() if p.is_file()}
    target.parent.mkdir(exist_ok=True);target.mkdir(mode=0o700)
    (target/'request.cnf').write_text('[req]\nprompt=no\ndistinguished_name=dn\n[dn]\nCN=localhost\n',encoding='ascii')
    (target/'leaf.cnf').write_text('basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:localhost,IP:127.0.0.1\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\n',encoding='ascii')
    # Failures retain partial files for inspection; never overwrite or auto-delete them.
    tls.openssl('req','-new','-newkey','rsa:3072','-noenc','-sha256','-config',target/'request.cnf','-keyout',target/'server.key','-out',target/'server.csr')
    os.chmod(target/'server.key',0o600)
    tls.openssl('x509','-req','-in',target/'server.csr','-CA',ca/'ca.crt','-CAkey',ca/'ca.key','-set_serial','0x'+os.urandom(16).hex(),'-days','90','-sha256','-extfile',target/'leaf.cnf','-out',target/'server.crt')
    after={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ca.iterdir() if p.is_file()}
    if before!=after:raise ValueError('Retained CA material changed')
    return {**verify(),'compose_certificate_files_unchanged':True}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['generate','verify'])
    group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true')
    args=parser.parse_args(argv)
    try:
        if not args.run:print(json.dumps({'dry_run':True,'action':args.action,'host_trust_changed':False,'ca_replaced':False}));return 0
        print(json.dumps(generate() if args.action=='generate' else verify()));return 0
    except Exception:
        print('Kubernetes TLS failed; existing material retained; raw output withheld.');return 1

if __name__=='__main__':raise SystemExit(main())
