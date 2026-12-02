"""Ephemeral private federation operator; aggregate output, no assertions or credentials."""
import json
import os
from pathlib import Path
import sys
import time
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET

ENTITY='https://localhost:8443/idp/realms/enterprise'
ENDPOINT=ENTITY+'/protocol/saml'


def database():
    import psycopg
    from psycopg import sql
    from identity_operator import validate_role
    values=json.loads(Path('/operator/federation.json').read_text());password=values['db_password']
    if not isinstance(password,str) or len(password)!=64:raise ValueError('Invalid fixture credential')
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL'],autocommit=True,connect_timeout=5) as conn:
        row=conn.execute("SELECT rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls,rolcanlogin FROM pg_roles WHERE rolname='resolve_federation'").fetchone()
        if row is None:
            conn.execute(sql.SQL('CREATE ROLE resolve_federation LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS').format(sql.Literal(password)))
        else:
            member=conn.execute("SELECT EXISTS(SELECT 1 FROM pg_auth_members WHERE member=(SELECT oid FROM pg_roles WHERE rolname='resolve_federation'))").fetchone()[0]
            validate_role(row,member)
        owner=conn.execute("SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname='keycloak_federation'").fetchone()
        if owner is None:conn.execute('CREATE DATABASE keycloak_federation OWNER resolve_federation')
        elif owner[0]!='resolve_federation':raise ValueError('Existing federation database owner differs')
        with psycopg.connect(host='postgres',dbname='keycloak_federation',user='resolve_federation',password=password,connect_timeout=5) as test:test.execute('SELECT 1')
        conn.execute('REVOKE ALL ON DATABASE keycloak_federation FROM PUBLIC')
        conn.execute('GRANT CONNECT,TEMPORARY ON DATABASE keycloak_federation TO resolve_federation')
    return {'status':'ok','database_ready':True,'database_created':owner is None,'password_rotated':False}


def metadata(raw):
    if len(raw)>1024*1024 or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('Unsafe metadata')
    root=ET.fromstring(raw);ns={'m':'urn:oasis:names:tc:SAML:2.0:metadata','d':'http://www.w3.org/2000/09/xmldsig#'}
    if root.tag!='{'+ns['m']+'}EntityDescriptor' or root.get('entityID')!=ENTITY:raise ValueError('Unexpected IdP entity')
    descriptor=root.find('m:IDPSSODescriptor',ns)
    if descriptor is None:raise ValueError('Missing IdP descriptor')
    posts=[item for item in descriptor.findall('m:SingleSignOnService',ns) if item.get('Binding')=='urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST']
    if len(posts)!=1 or posts[0].get('Location')!=ENDPOINT:raise ValueError('Unexpected SSO endpoint')
    certs=[node.text.strip() for node in descriptor.findall("m:KeyDescriptor[@use='signing']/d:KeyInfo/d:X509Data/d:X509Certificate",ns) if node.text and node.text.strip()]
    if not certs:raise ValueError('Missing signing certificate')
    return {'certificate':certs[0],'signing_certificates':len(certs)}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError('Unexpected identity redirect')


def verify(material=False):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    deadline=time.monotonic()+150
    while True:
        try:
            with opener.open('http://federation:8080/idp/realms/enterprise/protocol/saml/descriptor',timeout=5) as response:
                result=metadata(response.read(1024*1024+1))
            break
        except (urllib.error.URLError,TimeoutError):
            if time.monotonic()>deadline:raise ValueError('Federation startup timeout')
            time.sleep(2)
    output={'status':'ok','metadata_verified':True,'canonical_entity':True,'signing_certificates':result['signing_certificates']}
    if material:output['certificate']=result['certificate']
    return output


if __name__=='__main__':
    try:
        action=sys.argv[1]
        if action not in ('database','verify','material','broker','drill-prepare','drill-mismatch','drill-reset','drill-status','repair-logout'):raise ValueError('Unknown action')
        if action=='repair-logout':
            from saml_broker import repair_logout
            result=repair_logout()
        elif action.startswith('drill-'):
            from saml_broker import drill
            from identity_operator import Client,sp_certificate
            client=Client();client.login_service()
            result=drill(client,action.removeprefix('drill-'),verify(True)['certificate'] if action=='drill-prepare' else None,sp_certificate()['certificate'] if action=='drill-prepare' else None)
        elif action=='broker':
            from saml_broker import provision
            result=provision(verify(True)['certificate'])
        else:result=database() if action=='database' else verify(action=='material')
        print(json.dumps(result))
    except Exception:
        print(json.dumps({'status':'failed','detail':'Federation operator failed; raw data withheld'}));sys.exit(1)
