"""Private Keycloak foundation; dry-run by default, preserves existing credentials."""
import selection
import argparse
import http.client
import ssl
import urllib.parse
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tls

ROOT=Path(__file__).resolve().parents[1]
NAMES=('KC_DB_PASSWORD','KC_BOOTSTRAP_ADMIN_USERNAME','KC_BOOTSTRAP_ADMIN_PASSWORD')

def secret_dir():
    path=ROOT/'secrets/identity'
    if path.resolve()!=path.absolute():raise ValueError('Linked secret directory refused')
    return path

def setup():
    path=secret_dir();file=path/'runtime.env'
    if path.exists():
        if not file.is_file() or file.resolve()!=file.absolute():raise ValueError('Partial credentials preserved')
        values=dict(line.split('=',1) for line in file.read_text().splitlines() if '=' in line)
        if set(values)!=set(NAMES) or not all(values.values()):raise ValueError('Partial credentials preserved')
        setup_users();setup_service()
        return
    if os.name=='nt' and sys.version_info<(3,12,4):raise ValueError('Protected mkdir requires newer Python')
    path.parent.mkdir(exist_ok=True);path.mkdir(mode=0o700)
    values={NAMES[0]:secrets.token_hex(32),NAMES[1]:'resolve_operator',NAMES[2]:secrets.token_hex(32)}
    with file.open('x',encoding='ascii') as output:output.write(''.join(k+'='+v+'\n' for k,v in values.items()))
    os.chmod(file,0o600)
    setup_users();setup_service()

USER_NAMES=('northstar-admin','northstar-member','cedar-admin','cedar-member','northstar-support','lab-instructor')

def setup_users():
    folder=secret_dir();file=folder/'users.json'
    if file.exists():
        if file.resolve()!=file.absolute():raise ValueError('Linked fixture file refused')
        values=json.loads(file.read_text())
        if set(values)!=set(USER_NAMES) or not all(isinstance(v,str) and len(v)>=32 for v in values.values()):raise ValueError('Partial fixture credentials preserved')
        return
    if not folder.is_dir():raise ValueError('Run identity setup first')
    with file.open('x',encoding='ascii') as output:json.dump({name:secrets.token_hex(32) for name in USER_NAMES},output)
    os.chmod(file,0o600)

def read_service():
    file=secret_dir()/'service.json'
    if file.resolve()!=file.absolute():raise ValueError('Linked service credentials refused')
    value=json.loads(file.read_text())
    if set(value)!= {'client_id','secret','active','retired'} or value['client_id']!='resolve-operator' or not isinstance(value['secret'],str) or len(value['secret'])<32 or type(value['active']) is not bool or type(value['retired']) is not bool:raise ValueError('Invalid service credentials preserved')
    return value

def setup_service():
    file=secret_dir()/'service.json'
    if file.exists():read_service();return
    if not file.parent.is_dir():raise ValueError('Identity setup required')
    with file.open('x',encoding='ascii') as output:json.dump({'client_id':'resolve-operator','secret':secrets.token_hex(32),'active':False,'retired':False},output)
    os.chmod(file,0o600)

def mark_service(**changes):
    if set(changes)-{'active','retired'} or any(type(v) is not bool for v in changes.values()):raise ValueError('Invalid service state')
    value=read_service();value.update(changes)
    path=secret_dir()/'service.json';pending=path.with_suffix('.pending')
    with pending.open('x',encoding='ascii') as output:json.dump(value,output)
    os.chmod(pending,0o600);pending.replace(path)


def environment():
    return {k:v for k,v in os.environ.items() if not k.upper().startswith(('DOCKER_','COMPOSE_')) and k.upper() not in ('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','NO_PROXY','KC_BOOTSTRAP_ADMIN_USERNAME','KC_BOOTSTRAP_ADMIN_PASSWORD')}

def command(*args):
    return [*tls.compose_command(True),'-f',str(ROOT/'compose.identity.yaml'),*args]

def run(args,input=None):
    result=subprocess.run(args,cwd=ROOT,env=environment(),input=input,capture_output=True,timeout=300)
    if result.returncode:raise ValueError('Identity operation failed; raw output withheld')
    return result.stdout

def compose(*args):
    selection.guard_legacy(args)
    return run(command(*args))

def operator(action):
    raw=compose('--profile','identity-tools','run','--rm','--no-deps','identity-operator',action)
    # Operator stdout contains only allowlisted aggregate results.
    value=json.loads(raw)
    if value.get('status')!='ok':raise ValueError('Operator verification failed')
    return value

def backup_restore(database='resolve'):
    if database not in ('resolve','keycloak','keycloak_federation'):raise ValueError('Unapproved backup target')
    # Only a fresh per-attempt directory and database may be removed in the drill.
    parent=ROOT/'backups'
    if parent.resolve()!=parent.absolute():raise ValueError('Linked backup path refused')
    parent.mkdir(exist_ok=True)
    folder=parent/('identity-'+secrets.token_hex(8));folder.mkdir(mode=0o700)
    dump=run([*tls.compose_command(False),'exec','-T','postgres','pg_dump','-U','resolve_admin','-d',database,'-Fc'])
    with (folder/(database+'.dump')).open('xb') as output:output.write(dump)
    db='resolve_restore_'+secrets.token_hex(8)
    base=[*tls.compose_command(False),'exec','-T','postgres']
    run([*base,'createdb','-U','resolve_admin',db])
    try:
        run([*base,'pg_restore','-U','resolve_admin','-d',db,'--exit-on-error'],input=dump)
        query='SELECT (SELECT count(*) FROM tickets),(SELECT count(*) FROM organizations),(SELECT count(*) FROM audit_events);' if database=='resolve' else 'SELECT (SELECT count(*) FROM realm),(SELECT count(*) FROM user_entity),(SELECT count(*) FROM client),(SELECT count(*) FROM credential);'
        if database=='keycloak_federation' and run([*base,'psql','-U','resolve_admin','-d',database,'-Atc',"SELECT to_regclass('public.realm') IS NOT NULL;"]).strip()==b'f':
            query="SELECT count(*) FROM information_schema.tables WHERE table_schema='public';"
        before=run([*base,'psql','-U','resolve_admin','-d',database,'-Atc',query])
        after=run([*base,'psql','-U','resolve_admin','-d',db,'-Atc',query])
        if before!=after:raise ValueError('Restore row counts differ; inspect backup before topology change')
    finally:
        run([*base,'dropdb','-U','resolve_admin',db])
    return {'backup_retained':True,'restore_counts_match':True}

def validate_http_identity(status,headers,mode):
    if mode=='oidc':
        if status!=308 or headers.get('Location')!='https://localhost:8443/':raise ValueError('HTTP identity redirect differs')
    elif status!=404:raise ValueError('HTTP identity endpoint exposed')


def verify_gateway():
    context=ssl.create_default_context(cafile=str(tls.certificate_dir()/'ca.crt'))
    def request(path,secure=True,headers=None):
        conn=http.client.HTTPSConnection('localhost',8443,context=context,timeout=10) if secure else http.client.HTTPConnection('127.0.0.1',8088,timeout=10)
        try:
            conn.request('GET',path,headers=headers or {})
            response=conn.getresponse()
            return response.status,dict(response.getheaders()),response.read(1024*1024)
        finally:conn.close()
    discovery='/auth/realms/resolve/.well-known/openid-configuration'
    status,_,body=request(discovery,headers={'X-Forwarded-Host':'external.example','X-Forwarded-Proto':'http'})
    expected='https://localhost:8443/auth/realms/resolve'
    if status!=200 or json.loads(body)['issuer']!=expected:raise ValueError('Gateway discovery failed')
    denied=['/auth/admin/','/auth/realms/master/','/auth/realms/master/.well-known/openid-configuration','/auth/health/ready','/auth/metrics','/auth/realms/resolve/account/','/auth/realms/resolve/../master/','/auth/realms/resolve/%2e%2e/master/']
    for path in denied:
        if request(path)[0]!=404:raise ValueError('Private route was exposed')
    http_status,http_headers,_=request(discovery,False)
    validate_http_identity(http_status,http_headers,selection.read_mode())
    auth=expected.removeprefix('https://localhost:8443')+'/protocol/openid-connect/auth?'+urllib.parse.urlencode({
        'client_id':'resolve-web','redirect_uri':'https://localhost:8443/','response_type':'code','scope':'openid',
        'code_challenge':'a'*43,'code_challenge_method':'S256','state':'gateway-probe'})
    status,headers,body=request(auth)
    if status!=200 or b'kc-form-login' not in body:raise ValueError('Login form unavailable')
    policy=headers.get('Content-Security-Policy','')
    if not policy or "form-action 'self'" in policy:raise ValueError('Keycloak CSP was replaced')
    return {'gateway_verified':True,'canonical_issuer':True,'denied_paths':len(denied),'http_identity_denied':http_status==404,'http_identity_redirected':http_status==308,'login_form':True,'keycloak_csp':True,'browser_trust_changed':False}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['setup','preflight','start','provision','verify','gateway','verify-gateway','setup-users','users','migrate-api','audience','operator-setup','verify-operator','retire-bootstrap','reconcile-retirement','rotation-prepare','rotation-activate','rotation-reset','rotation-status'])
    mode=parser.add_mutually_exclusive_group();mode.add_argument('--run',action='store_true');mode.add_argument('--dry-run',action='store_true')
    args=parser.parse_args(argv)
    if not args.run:
        print(json.dumps({'dry_run':True,'action':args.action,'project':'project-resolve','existing_credentials_preserved':True,'auth_cutover':False}));return 0
    try:
        if args.action=='setup':setup();result={'credentials_ready':True}
        elif args.action=='setup-users':setup_users();result={'fixture_credentials_ready':True}
        elif args.action=='users':
            setup_users();result=backup_restore('keycloak');result.update(operator('users'))
        elif args.action=='operator-setup':
            setup_service();result=backup_restore('keycloak');result.update(operator('operator-setup'));mark_service(active=True)
        elif args.action=='verify-operator':result=operator('verify-operator')
        elif args.action=='reconcile-retirement':
            if not read_service()['active']:raise ValueError('Service operator must be active first')
            result=operator('reconcile-retirement');mark_service(retired=True)
        elif args.action=='retire-bootstrap':
            if not read_service()['active']:raise ValueError('Service operator must be active first')
            result=backup_restore('keycloak');result.update(operator('retire-bootstrap'));mark_service(retired=True)
        elif args.action.startswith('rotation-'):
            result={} if args.action=='rotation-status' else backup_restore('keycloak')
            result.update(operator(args.action))
        elif args.action=='audience':
            result=backup_restore('keycloak');result.update(operator('audience'))
        elif args.action=='migrate-api':
            result=backup_restore()
            compose('run','--rm','--no-deps','--build','migrate')
            compose('up','-d','--no-deps','--build','--wait','api')
            result.update({'api_migrated':True,'auth_cutover':False})
        elif args.action=='preflight':
            tls.verify_files();compose('config','--quiet');result={'configuration_valid':True}
        elif args.action=='gateway':
            tls.verify_files();compose('config','--quiet');operator('verify')
            # Recreate the project-owned web service to load the changed config.
            compose('up','-d','--no-deps','--no-build','--force-recreate','web')
            result={'gateway_enabled':True,'auth_cutover':False}
        elif args.action=='verify-gateway':result=verify_gateway()
        elif args.action=='start':
            tls.verify_files();compose('config','--quiet')
            result=backup_restore()
            operator('database')
            compose('up','-d','--no-deps','--wait','postgres')
            compose('up','-d','--no-deps','keycloak')
            result.update(operator('provision'))
        else:result=operator(args.action)
        print(json.dumps(result));return 0
    except Exception:
        print('Identity operation failed; existing material preserved; raw output withheld.');return 1

if __name__=='__main__':raise SystemExit(main())
