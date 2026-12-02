"""Ephemeral internal operator. Never prints credentials, tokens or raw responses."""
from pathlib import Path
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE='http://keycloak:8080/auth'
ISSUER='https://localhost:8443/auth/realms/resolve'

def realm_config():
    return {'realm':'resolve','enabled':True,'registrationAllowed':False,'resetPasswordAllowed':False,
            'accessTokenLifespan':120,'revokeRefreshToken':True,'refreshTokenMaxReuse':0,'sslRequired':'external'}

def client_config():
    return {'clientId':'resolve-web','enabled':True,'protocol':'openid-connect','publicClient':True,
            'standardFlowEnabled':True,'directAccessGrantsEnabled':False,'implicitFlowEnabled':False,
            'serviceAccountsEnabled':False,'redirectUris':['https://localhost:8443/'],
            'webOrigins':['https://localhost:8443'],
            'attributes':{'pkce.code.challenge.method':'S256','post.logout.redirect.uris':'https://localhost:8443/'},
            'protocolMappers':[{'name':'resolve-api-audience','protocol':'openid-connect','protocolMapper':'oidc-audience-mapper',
             'consentRequired':False,'config':{'included.custom.audience':'resolve-api','id.token.claim':'false','access.token.claim':'true'}}]}

def repair_audience(client):
    clients=client.request('/admin/realms/resolve/clients?clientId=resolve-web')
    if len(clients)!=1:raise ValueError('Client absent or ambiguous')
    matches=[m for m in clients[0].get('protocolMappers',[]) if m.get('name')=='resolve-api-audience']
    if len(matches)!=1:raise ValueError('Audience mapper absent or ambiguous')
    mapper=matches[0];expected=client_config()['protocolMappers'][0]
    config=dict(mapper.get('config',{}))
    if config.get('userinfo.token.claim')=='false':config.pop('userinfo.token.claim')
    if config==expected['config']:
        check_contract(mapper,expected);return
    legacy={**expected,'config':{'included.client.audience':'resolve-api','id.token.claim':'false','access.token.claim':'true'}}
    check_contract(mapper,legacy)
    if config!=legacy['config']:raise ValueError('Unrecognized audience mapper')
    client.request('/admin/realms/resolve/clients/'+clients[0]['id']+'/protocol-mappers/models/'+mapper['id'],'PUT',{**mapper,'config':{**{k:v for k,v in mapper['config'].items() if k!='included.client.audience'},**expected['config']}})

def audience():
    client=Client();client.login();repair_audience(client)
    return provision(False)


def check_contract(actual,expected):
    for key,value in expected.items():
        if isinstance(value,dict):check_contract(actual.get(key,{}),value)
        elif isinstance(value,list) and value and isinstance(value[0],dict):
            for item in value:
                found=[a for a in actual.get(key,[]) if a.get('name')==item['name']]
                if len(found)!=1:raise ValueError('Existing configuration differs')
                check_contract(found[0],item)
        elif actual.get(key)!=value:raise ValueError('Existing configuration differs')

def validate_role(flags,has_memberships):
    if flags!=(False,False,False,False,False,True) or has_memberships:
        raise ValueError('Existing identity role privileges or memberships differ')

def database():
    import psycopg
    from psycopg import sql
    password=os.environ['KC_DB_PASSWORD']
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL'],autocommit=True,connect_timeout=5) as conn:
        row=conn.execute("SELECT rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls,rolcanlogin FROM pg_roles WHERE rolname='resolve_identity'").fetchone()
        if row is None:
            conn.execute(sql.SQL('CREATE ROLE resolve_identity LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS').format(sql.Literal(password)))
        else:
            memberships=conn.execute("SELECT EXISTS (SELECT 1 FROM pg_auth_members WHERE member=(SELECT oid FROM pg_roles WHERE rolname='resolve_identity'))").fetchone()[0]
            validate_role(row,memberships)
        owner=conn.execute("SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname='keycloak'").fetchone()
        if owner is None:conn.execute('CREATE DATABASE keycloak OWNER resolve_identity')
        elif owner[0]!='resolve_identity':raise ValueError('Existing identity database owner differs')
        # Password is checked rather than rotated; mismatch stops provisioning.
        with psycopg.connect(host='postgres',dbname='keycloak',user='resolve_identity',password=password,connect_timeout=5) as test:
            test.execute('SELECT 1')
        conn.execute('REVOKE ALL ON DATABASE keycloak FROM PUBLIC')
        conn.execute('GRANT CONNECT,TEMPORARY ON DATABASE keycloak TO resolve_identity')
    return {'status':'ok','database_ready':True,'password_rotated':False}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError('Unexpected identity redirect')

class Client:
    def __init__(self):
        self.token=None
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    def request(self,path,method='GET',data=None,form=False):
        headers={}
        if self.token:headers['Authorization']='Bearer '+self.token
        if data is not None:
            data=urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
            headers['Content-Type']='application/x-www-form-urlencoded' if form else 'application/json'
        req=urllib.request.Request(BASE+path,data=data,headers=headers,method=method)
        with self.opener.open(req,timeout=5) as response:
            raw=response.read(1024*1024+1)
            if len(raw)>1024*1024:raise ValueError('Response too large')
            return json.loads(raw) if raw else None
    def login(self):
        # Administrative bootstrap only; resolve-web password grants stay disabled.
        result=self.request('/realms/master/protocol/openid-connect/token','POST',{
            'grant_type':'password','client_id':'admin-cli','username':os.environ['KC_BOOTSTRAP_ADMIN_USERNAME'],
            'password':os.environ['KC_BOOTSTRAP_ADMIN_PASSWORD']},True)
        self.token=result['access_token']

def provision(create=True):
    client=Client()
    deadline=time.monotonic()+150
    while True:
        try:
            client.request('/realms/master/.well-known/openid-configuration');break
        except (urllib.error.URLError,TimeoutError):
            if time.monotonic()>deadline:raise ValueError('Identity startup timeout')
            time.sleep(2)
    client.login()
    try:realm=client.request('/admin/realms/resolve')
    except urllib.error.HTTPError as exc:
        if exc.code!=404 or not create:raise
        client.request('/admin/realms','POST',realm_config())
        realm=client.request('/admin/realms/resolve')
    check_contract(realm,realm_config())
    clients=client.request('/admin/realms/resolve/clients?clientId=resolve-web')
    if not clients and create:
        client.request('/admin/realms/resolve/clients','POST',client_config())
        clients=client.request('/admin/realms/resolve/clients?clientId=resolve-web')
    if len(clients)!=1:raise ValueError('Client absent or ambiguous')
    check_contract(clients[0],client_config())
    discovery=client.request('/realms/resolve/.well-known/openid-configuration')
    if discovery['issuer']!=ISSUER:raise ValueError('Issuer differs')
    keys=client.request('/realms/resolve/protocol/openid-connect/certs')['keys']
    if not any(k.get('alg')=='RS256' and k.get('use')=='sig' for k in keys):raise ValueError('Signing key absent')
    return {'status':'ok','realm_contract':True,'client_pkce_contract':True,'issuer_verified':True,'jwks_rs256':True,'auth_cutover':False}

FIXTURES={'northstar-admin':('northstar','customer_admin'),'northstar-member':('northstar','customer_member'),
          'cedar-admin':('cedar','customer_admin'),'cedar-member':('cedar','customer_member'),
          'northstar-support':('northstar','support_engineer'),'lab-instructor':None}

def ensure_profile(client):
    path='/admin/realms/resolve/users/profile'
    config=client.request(path)
    expected={'name':'resolve.fixture','multivalued':False,'permissions':{'view':['admin'],'edit':['admin']},'validations':{'length':{'max':10}}}
    attributes=config.get('attributes',[])
    matches=[item for item in attributes if item.get('name')=='resolve.fixture']
    if not matches:
        config['attributes']=[*attributes,expected]
        client.request(path,'PUT',config)
    else:
        if len(matches)!=1:raise ValueError('Fixture profile ambiguous')
        check_contract(matches[0],expected)

def ensure_user(client,username,password):
    path='/admin/realms/resolve/users?'+urllib.parse.urlencode({'username':username,'exact':'true'})
    users=client.request(path)
    if not users:
        client.request('/admin/realms/resolve/users','POST',{'username':username,'enabled':True,'attributes':{'resolve.fixture':['v1']},
            'credentials':[{'type':'password','value':password,'temporary':False}]})
        users=client.request(path)
    if len(users)!=1:raise ValueError('Fixture identity absent or ambiguous')
    user=users[0]
    if user.get('username')!=username or not user.get('enabled') or user.get('attributes',{}).get('resolve.fixture')!=['v1']:raise ValueError('Existing fixture identity differs')
    return user['id']

def users():
    import psycopg
    from psycopg.conninfo import conninfo_to_dict
    credentials=json.loads(Path('/operator/users.json').read_text())
    if set(credentials)!=set(FIXTURES):raise ValueError('Incomplete fixture credentials')
    client=Client();client.login();ensure_profile(client)
    settings=conninfo_to_dict(os.environ['ADMIN_DATABASE_URL']);settings['dbname']='resolve'
    with psycopg.connect(**settings) as conn:
        if not conn.execute("SELECT to_regclass('public.memberships')").fetchone()[0]:raise ValueError('Membership migration required')
        for username,assignment in FIXTURES.items():
            subject=ensure_user(client,username,credentials[username])
            if assignment is None:continue
            tenant,role=assignment
            conn.execute('INSERT INTO memberships (issuer,subject,tenant_id,role) VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING',(ISSUER,subject,tenant,role))
            row=conn.execute('SELECT role FROM memberships WHERE issuer=%s AND subject=%s AND tenant_id=%s',(ISSUER,subject,tenant)).fetchone()
            if row[0]!=role:raise ValueError('Existing membership role differs')
    return {'status':'ok','fixture_users':len(FIXTURES),'assigned_memberships':5,'passwords_rotated':False}

if __name__=='__main__':
    try:
        action=sys.argv[1]
        result=database() if action=='database' else users() if action=='users' else audience() if action=='audience' else provision(action=='provision')
        print(json.dumps(result))
    except Exception:
        print(json.dumps({'status':'failed','detail':'Identity operator failed; raw data withheld'}));sys.exit(1)
