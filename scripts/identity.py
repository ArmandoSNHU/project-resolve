"""Private Keycloak foundation; dry-run by default, preserves existing credentials."""
import argparse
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
        return
    if os.name=='nt' and sys.version_info<(3,12,4):raise ValueError('Protected mkdir requires newer Python')
    path.parent.mkdir(exist_ok=True);path.mkdir(mode=0o700)
    values={NAMES[0]:secrets.token_hex(32),NAMES[1]:'resolve_operator',NAMES[2]:secrets.token_hex(32)}
    with file.open('x',encoding='ascii') as output:output.write(''.join(k+'='+v+'\n' for k,v in values.items()))
    os.chmod(file,0o600)

def environment():
    return {k:v for k,v in os.environ.items() if not k.upper().startswith(('DOCKER_','COMPOSE_')) and k.upper() not in ('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','NO_PROXY')}

def command(*args):
    return [*tls.compose_command(True),'-f',str(ROOT/'compose.identity.yaml'),*args]

def run(args,input=None):
    result=subprocess.run(args,cwd=ROOT,env=environment(),input=input,capture_output=True,timeout=300)
    if result.returncode:raise ValueError('Identity operation failed; raw output withheld')
    return result.stdout

def compose(*args):return run(command(*args))

def operator(action):
    raw=compose('--profile','identity-tools','run','--rm','--no-deps','identity-operator',action)
    # Operator stdout contains only allowlisted aggregate results.
    value=json.loads(raw)
    if value.get('status')!='ok':raise ValueError('Operator verification failed')
    return value

def backup_restore():
    # Only a fresh per-attempt directory and database may be removed in the drill.
    parent=ROOT/'backups'
    if parent.resolve()!=parent.absolute():raise ValueError('Linked backup path refused')
    parent.mkdir(exist_ok=True)
    folder=parent/('identity-'+secrets.token_hex(8));folder.mkdir(mode=0o700)
    dump=run([*tls.compose_command(False),'exec','-T','postgres','pg_dump','-U','resolve_admin','-d','resolve','-Fc'])
    with (folder/'resolve.dump').open('xb') as output:output.write(dump)
    db='resolve_restore_'+secrets.token_hex(8)
    base=[*tls.compose_command(False),'exec','-T','postgres']
    run([*base,'createdb','-U','resolve_admin',db])
    try:
        run([*base,'pg_restore','-U','resolve_admin','-d',db,'--exit-on-error'],input=dump)
        query='SELECT (SELECT count(*) FROM tickets),(SELECT count(*) FROM organizations),(SELECT count(*) FROM audit_events);'
        before=run([*base,'psql','-U','resolve_admin','-d','resolve','-Atc',query])
        after=run([*base,'psql','-U','resolve_admin','-d',db,'-Atc',query])
        if before!=after:raise ValueError('Restore row counts differ; inspect backup before topology change')
    finally:
        run([*base,'dropdb','-U','resolve_admin',db])
    return {'backup_retained':True,'restore_counts_match':True}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['setup','preflight','start','provision','verify'])
    mode=parser.add_mutually_exclusive_group();mode.add_argument('--run',action='store_true');mode.add_argument('--dry-run',action='store_true')
    args=parser.parse_args(argv)
    if not args.run:
        print(json.dumps({'dry_run':True,'action':args.action,'project':'project-resolve','existing_credentials_preserved':True,'auth_cutover':False}));return 0
    try:
        if args.action=='setup':setup();result={'credentials_ready':True}
        elif args.action=='preflight':
            tls.verify_files();compose('config','--quiet');result={'configuration_valid':True}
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
