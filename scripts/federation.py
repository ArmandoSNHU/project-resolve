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
        'saml_single_logout_service_url_post':SP+'/broker/enterprise-saml/endpoint',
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


def gateway_request(path):
    import http.client
    import ssl
    connection=http.client.HTTPSConnection('localhost',8443,context=ssl.create_default_context(),timeout=10)
    try:
        connection.request('GET',path)
        response=connection.getresponse()
        return response.status,dict(response.getheaders()),response.read(1024*1024+1)
    finally:connection.close()


def verify_gateway():
    import xml.etree.ElementTree as ET
    status,_,raw=gateway_request('/idp/realms/enterprise/protocol/saml/descriptor')
    if status!=200 or len(raw)>1024*1024 or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('Invalid gateway metadata')
    root=ET.fromstring(raw)
    if root.tag!='{urn:oasis:names:tc:SAML:2.0:metadata}EntityDescriptor' or root.get('entityID')!='https://localhost:8443/idp/realms/enterprise':raise ValueError('Unexpected gateway issuer')
    denied=['/idp','/idp/admin/','/idp/realms/master/','/idp/health/ready','/idp/metrics','/idp/realms/enterprise/account/','/idp/realms/enterprise/../master/','/idp/realms/enterprise/%2e%2e/master/','/idp/realms/enterprise/protocol/openid-connect/token','/auth/realms/resolve/broker/unknown/login','/auth/realms/resolve/broker/enterprise-saml/unapproved']
    for path in denied:
        if gateway_request(path)[0]!=404:raise ValueError('Private identity route exposed')
    return {'gateway_verified':True,'canonical_entity':True,'denied_paths':len(denied),'system_tls_trust':True}


def repair_logout(finish_only=False):
    recovery=folder()/'recovery.env'
    if recovery.resolve()!=recovery.absolute():raise ValueError('Linked recovery material refused')
    if not recovery.exists():
        if finish_only:raise ValueError('Missing recovery material')
        with recovery.open('x',encoding='ascii') as output:output.write('RESOLVE_FEDERATION_RECOVERY_SECRET='+secrets.token_hex(32)+'\n')
        os.chmod(recovery,0o600)
    if not re.fullmatch(r'RESOLVE_FEDERATION_RECOVERY_SECRET=[0-9a-f]{64}\n',recovery.read_text()):raise ValueError('Invalid recovery material preserved')
    # Only the known initial seed may be amended; credentials/other fields stay exact.
    seed_path=folder()/'enterprise-realm.json'
    if seed_path.resolve()!=seed_path.absolute():raise ValueError('Linked realm seed refused')
    existing=json.loads(seed_path.read_text());certificate=existing['clients'][0]['attributes']['saml.signing.certificate']
    expected=realm_seed(credentials(),certificate)
    legacy=json.loads(json.dumps(expected));del legacy['clients'][0]['attributes']['saml_single_logout_service_url_post']
    if existing not in (legacy,expected):raise ValueError('Unexpected seed preserved')
    if not finish_only:
        identity.backup_restore('keycloak_federation')
        compose('--dry-run','stop','federation');compose('stop','federation')
        try:
            compose('--profile','federation-tools','run','--rm','--no-deps','--env-from-file',str(recovery),'federation','bootstrap-admin','service','--client-id','resolve-federation-recovery-v1','--client-secret:env','RESOLVE_FEDERATION_RECOVERY_SECRET','--no-prompt')
        finally:
            compose('start','federation');operator('verify')
    result=json.loads(identity.run([*command(),'-f',str(ROOT/'compose.federation-recovery.yaml'),'--profile','federation-tools','run','--rm','--no-deps','federation-operator','repair-logout']))
    if result.get('status')!='ok':raise ValueError('Recovery incomplete; use finish-repair')
    if existing==legacy:
        backup=folder()/'enterprise-realm.before-logout.json'
        if not backup.exists():
            with backup.open('xb') as output:output.write(seed_path.read_bytes())
            os.chmod(backup,0o600)
        pending=folder()/'enterprise-realm.pending'
        with pending.open('x',encoding='ascii') as output:json.dump(expected,output)
        os.chmod(pending,0o600);pending.replace(seed_path)
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['setup','seed','preflight','start','verify','verify-gateway','broker','drill-prepare','drill-mismatch','drill-reset','drill-status','repair-logout','finish-repair'])
    group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true')
    args=parser.parse_args(argv)
    if not args.run:
        print(json.dumps({'dry_run':True,'action':args.action,'project':'project-resolve','host_ports':[],'existing_secrets_preserved':True}));return 0
    try:
        if args.action in ('repair-logout','finish-repair'):result=repair_logout(args.action=='finish-repair')
        elif args.action.startswith('drill-'):
            if args.action!='drill-status':identity.backup_restore('keycloak')
            result=operator(args.action)
        elif args.action=='broker':
            identity.backup_restore('keycloak');identity.backup_restore('resolve')
            result=operator('broker')
        elif args.action=='verify-gateway':result=verify_gateway()
        elif args.action=='setup':setup();result={'credentials_ready':True}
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
