"""Explicit local authentication transition. Dry-run by default; never edits secrets."""
import argparse
import http.client
import json
import ssl
import time
import identity
from selection import save_mode


def compose(mode,*args):
    if mode not in ('oidc','bootstrap'):raise ValueError('Unknown mode')
    return identity.run([*identity.tls.compose_command(True),'-f',str(identity.ROOT/'compose.identity.yaml'),'-f',str(identity.ROOT/('compose.'+mode+'.yaml')),*args])


def request(path,system_trust=False,headers=None,secure=True):
    context=ssl.create_default_context() if system_trust else ssl.create_default_context(cafile=str(identity.tls.certificate_dir()/'ca.crt'))
    conn=http.client.HTTPSConnection('localhost',8443,context=context,timeout=10) if secure else http.client.HTTPConnection('127.0.0.1',8088,timeout=10)
    try:
        conn.request('GET',path,headers=headers or {})
        response=conn.getresponse()
        return response.status,dict(response.getheaders()),response.read(65536)
    finally:conn.close()


def verify_system_trust():
    # No explicit CA file or bypass. System trust must succeed before any mutation.
    if request('/health/live',system_trust=True)[0]!=200:raise ValueError('System TLS trust/live check failed')


def verify_mode(mode):
    for attempt in range(15):
        try:
            status,_,raw=request('/api/v1/auth-config')
            if status==200 and json.loads(raw)=={'mode':mode} and request('/health/ready')[0]==200:break
        except (OSError,ValueError,http.client.HTTPException):pass
        if attempt==14:raise ValueError('Mode/readiness verification failed')
        time.sleep(1)
    if mode=='oidc':
        # Read retained bootstrap tokens only into memory for rejection probes.
        values=dict(line.split('=',1) for line in (identity.ROOT/'.env').read_text().splitlines() if '=' in line and not line.startswith('#'))
        for key in ('NORTHSTAR_TOKEN','CEDAR_TOKEN'):
            token=values[key].strip().strip(chr(34)).strip(chr(39))
            if request('/api/v1/me',headers={'Authorization':'Bearer '+token})[0]!=401:raise ValueError('Bootstrap token accepted')
        status,headers,_=request('/untrusted-path?probe=1',secure=False,headers={'Host':'external.invalid'})
        if status!=308 or headers.get('Location')!='https://localhost:8443/':raise ValueError('HTTP redirect is not fixed')
    return {'mode_verified':mode,'ready':True,'browser_acceptance':False}


def execute(mode):
    if mode not in ('oidc','bootstrap'):raise ValueError('Unknown mode')
    if mode=='oidc':
        verify_system_trust()
        identity.operator('verify')
    compose(mode,'config','--quiet')
    identity.backup_restore('resolve')
    identity.backup_restore('keycloak')
    save_mode(mode)
    # Intent is durable before recreation; failed OIDC cannot silently revert.
    # All containers/volumes/credentials retained except these two scoped recreations.
    compose(mode,'up','-d','--no-deps','--no-build','--force-recreate','--wait','api')
    compose(mode,'up','-d','--no-deps','--no-build','--force-recreate','web')
    return verify_mode(mode)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['oidc','bootstrap'])
    group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true')
    args=parser.parse_args(argv)
    if not args.run:
        print(json.dumps({'dry_run':True,'target_mode':args.mode,'project':'project-resolve','changed_keys':['RESOLVE_AUTH_MODE','RESOLVE_BOOTSTRAP_ENABLED'],'retained_secrets_unchanged':True,'oidc_runtime_bootstrap_tokens_removed':args.mode=='oidc','services_recreated':['api','web'],'backup_databases':['resolve','keycloak'],'automatic_fallback':False}));return 0
    try:
        print(json.dumps(execute(args.mode)));return 0
    except Exception:
        print('Authentication transition failed; no automatic fallback. Check system CA trust, readiness and selected overlay. Existing secrets and volumes retained.');return 1

if __name__=='__main__':raise SystemExit(main())
