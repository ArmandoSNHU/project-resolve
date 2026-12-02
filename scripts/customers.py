"""Local synthetic customer operator. Dry-run by default; no public signup or sends."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import identity

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from resolve.provisioning import validate_request


def folder(tenant):
    validate_request({'tenant_id':tenant,'display_name':'Synthetic','timezone':'UTC','default_severity':'S3'})
    path=ROOT/'secrets/provisioning'/tenant
    if path.resolve()!=path.absolute():raise ValueError('Linked provisioning path refused')
    return path


def manifest(tenant):
    path=folder(tenant)/'manifest.json'
    if path.resolve()!=path.absolute() or path.stat().st_size>16384:raise ValueError('Unsafe provisioning manifest')
    value=json.loads(path.read_text())
    if set(value)!={'request','username','password'}:raise ValueError('Invalid provisioning manifest')
    validate_request(value['request'])
    if value['request']['tenant_id']!=tenant or value['username']!=tenant+'-admin' or not isinstance(value['password'],str) or not re.fullmatch(r'[0-9a-f]{64}',value['password']):raise ValueError('Invalid manifest credentials; preserved')
    return value


def setup(data):
    data=validate_request(data);path=folder(data['tenant_id'])
    if path.exists():
        if manifest(data['tenant_id'])['request']!=data:raise ValueError('Existing request differs; preserved')
        return
    if os.name=='nt' and sys.version_info<(3,12,4):raise ValueError('Protected setup requires newer Python')
    path.parent.parent.mkdir(exist_ok=True);path.parent.mkdir(mode=0o700,exist_ok=True);path.mkdir(mode=0o700)
    file=path/'manifest.json'
    with file.open('x',encoding='utf-8') as target:json.dump({'request':data,'username':data['tenant_id']+'-admin','password':secrets.token_hex(32)},target)
    os.chmod(file,0o600)


def operator(tenant,action):
    manifest(tenant)
    env=identity.environment();env['RESOLVE_PROVISIONING_TENANT']=tenant
    args=[*identity.command(),'-f',str(ROOT/'compose.provisioning.yaml'),'--profile','customer-tools','run','--rm','--no-deps','customer-operator',action]
    result=subprocess.run(args,cwd=ROOT,env=env,capture_output=True,timeout=180)
    if result.returncode:raise ValueError('Customer operator failed; raw output withheld')
    value=json.loads(result.stdout)
    if value.get('status')!='ok':raise ValueError('Customer operator failed')
    return value


def execute(args):
    if args.action=='setup':
        if not args.name:raise ValueError('Synthetic display name required')
        setup({'tenant_id':args.tenant,'display_name':args.name,'timezone':args.timezone,'default_severity':args.severity})
        return {'manifest_ready':True,'tenant_id':args.tenant,'existing_credentials_preserved':True}
    manifest(args.tenant)
    identity.backup_restore('resolve')
    if args.action=='provision':identity.backup_restore('keycloak')
    return operator(args.tenant,args.action)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['setup','provision','disable','enable']);parser.add_argument('tenant')
    parser.add_argument('--name');parser.add_argument('--timezone',default='UTC');parser.add_argument('--severity',default='S3')
    group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true')
    args=parser.parse_args(argv)
    try:
        folder(args.tenant)
        if not args.run:print(json.dumps({'dry_run':True,'action':args.action,'tenant_id':args.tenant,'project':'project-resolve','external_sends':False}));return 0
        print(json.dumps(execute(args)));return 0
    except Exception:
        print('Customer operation failed; existing data/credentials preserved; raw output withheld.');return 1


if __name__=='__main__':raise SystemExit(main())
