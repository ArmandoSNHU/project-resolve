"""Private synthetic SAML identity-provider foundation. Dry-run by default."""
import argparse
import json
import os
from pathlib import Path
import secrets
import re
import sys
import identity

ROOT=Path(__file__).resolve().parents[1]
FIELDS={'db_password','user_password'}
SP='https://localhost:8443/auth/realms/resolve'


def folder():
    path=ROOT/'secrets/federation'
    if path.resolve()!=path.absolute():raise ValueError('Linked federation directory refused')
    return path


def credentials():
    path=folder()/'credentials.json'
    if path.resolve()!=path.absolute():raise ValueError('Linked credentials refused')
    value=json.loads(path.read_text())
    if set(value)!=FIELDS or any(not isinstance(v,str) or not re.fullmatch(r"[0-9a-f]{64}",v) for v in value.values()):raise ValueError('Invalid existing credentials preserved')
    return value


def setup():
    if os.name=='nt' and sys.version_info<(3,12,4):raise ValueError('Protected directory setup requires newer Python')
    path=folder()
    if path.exists():
        values=credentials();runtime=path/'runtime.env'
        if runtime.resolve()!=runtime.absolute() or runtime.read_text()!='KC_DB_PASSWORD='+values['db_password']+'\n':raise ValueError('Partial existing material preserved')
        return
    path.parent.mkdir(exist_ok=True);path.mkdir(mode=0o700)
    values={name:secrets.token_hex(32) for name in FIELDS}
    with (path/'credentials.json').open('x',encoding='ascii') as target:json.dump(values,target)
    with (path/'runtime.env').open('x',encoding='ascii') as target:target.write('KC_DB_PASSWORD='+values['db_password']+'\n')
    for name in ['credentials.json','runtime.env']:os.chmod(path/name,0o600)


def realm_seed(values,certificate):
    return {'id':'resolve-enterprise-fixture','realm':'enterprise','enabled':True,'registrationAllowed':False,'resetPasswordAllowed':False,'sslRequired':'external',
      'users':[{'id':'b8241d70-5825-42a9-89c8-ccf52ce6ac54','username':'cedar-federated','enabled':True,'email':'cedar-federated@resolve.invalid','emailVerified':True,'firstName':'Synthetic','lastName':'Federated Cedar','credentials':[{'type':'password','value':values['user_password'],'temporary':False}]}],
      'clients':[{'clientId':SP,'protocol':'saml','enabled':True,'publicClient':False,'frontchannelLogout':True,'redirectUris':[SP+'/broker/enterprise-saml/endpoint'],'attributes':{
        'saml.server.signature':'true','saml.assertion.signature':'true','saml.client.signature':'true','saml.signature.algorithm':'RSA_SHA256','saml.signing.certificate':certificate,
        'saml.authnstatement':'true','saml.force.post.binding':'true','saml_name_id_format':'username','saml_force_name_id_format':'true',
        'saml_assertion_consumer_url_post':SP+'/broker/enterprise-saml/endpoint'}}]}


def command(*args):
    return [*identity.command(),'-f',str(ROOT/'compose.federation.yaml'),*args]


def compose(*args):return identity.run(command(*args))


def operator(action):
    result=json.loads(compose('--profile','federation-tools','run','--rm','--no-deps','federation-operator',action))
    if result.get('status')!='ok':raise ValueError('Federation operator failed')
    return result


def seed():
    values=credentials();material=identity.operator('sp-certificate')
    expected=realm_seed(values,material['certificate']);path=folder()/'enterprise-realm.json'
    if path.exists():
        if path.resolve()!=path.absolute() or json.loads(path.read_text())!=expected:raise ValueError('Existing realm seed differs; preserved')
    else:
        with path.open('x',encoding='ascii') as target:json.dump(expected,target)
        os.chmod(path,0o600)
    return {'realm_seed_ready':True,'existing_secrets_preserved':True}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['setup','seed','preflight','start','verify'])
    group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true')
    args=parser.parse_args(argv)
    if not args.run:
        print(json.dumps({'dry_run':True,'action':args.action,'project':'project-resolve','host_ports':[],'existing_secrets_preserved':True}));return 0
    try:
        if args.action=='setup':setup();result={'credentials_ready':True}
        elif args.action=='seed':result=seed()
        elif args.action=='preflight':compose('config','--quiet');result={'configuration_valid':True}
        elif args.action=='start':
            compose('config','--quiet');result=operator('database')
            if not result['database_created']:result.update(identity.backup_restore('keycloak_federation'))
            compose('up','-d','--no-deps','federation')
            result.update(operator('verify'))
        else:result=operator('verify')
        print(json.dumps(result));return 0
    except Exception:
        print('Federation operation failed; existing material preserved; raw output withheld.');return 1


if __name__=='__main__':raise SystemExit(main())
