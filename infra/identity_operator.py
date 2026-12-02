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
        if service_settings().get('active'):return self.login_service()
        return self.login_bootstrap()
    def login_service(self):
        config=service_settings()
        result=self.request('/realms/resolve/protocol/openid-connect/token','POST',{'grant_type':'client_credentials','client_id':config['client_id'],'client_secret':config['secret']},True)
        self.token=result['access_token']
    def login_bootstrap(self):
        # Administrative bootstrap only; resolve-web password grants stay disabled.
        result=self.request('/realms/master/protocol/openid-connect/token','POST',{
            'grant_type':'password','client_id':'admin-cli','username':os.environ['KC_BOOTSTRAP_ADMIN_USERNAME'],
            'password':os.environ['KC_BOOTSTRAP_ADMIN_PASSWORD']},True)
        self.token=result['access_token']

def service_settings():
    path=Path('/operator/service.json')
    if not path.is_file():return {'active':False}
    value=json.loads(path.read_text())
    if value.get('client_id')!='resolve-operator' or not isinstance(value.get('secret'),str) or len(value['secret'])<32 or type(value.get('active')) is not bool or type(value.get('retired')) is not bool:raise ValueError('Invalid operator settings')
    return value

def service_client_config():
    return {'clientId':'resolve-operator','enabled':True,'protocol':'openid-connect','publicClient':False,'clientAuthenticatorType':'client-secret',
      'serviceAccountsEnabled':True,'standardFlowEnabled':False,'directAccessGrantsEnabled':False,'implicitFlowEnabled':False,
      'redirectUris':[],'webOrigins':[],'fullScopeAllowed':True,'attributes':{'resolve.operator':'v1'}}

def assert_service_claims(token):
    # Call only after the Admin API has authenticated this freshly issued token.
    # This is a capability check, not a replacement for server JWT validation.
    import base64
    part=token.split('.')[1]
    claims=json.loads(base64.urlsafe_b64decode(part+'='*((4-len(part)%4)%4)))
    required={'realm-admin','manage-realm','manage-users','manage-clients'}
    roles=claims.get('resource_access',{}).get('realm-management',{}).get('roles',[])
    if claims.get('iss')!=ISSUER or claims.get('azp')!='resolve-operator' or 'kc-admin-api' not in claims.get('scope','').split() or not required.issubset(roles):raise ValueError('Service administrative capabilities incomplete')


def verify_service():
    client=Client();client.login_service()
    check_contract(client.request('/admin/realms/resolve'),realm_config())
    assert_service_claims(client.token)
    try:client.request('/admin/realms/master')
    except urllib.error.HTTPError as exc:
        if exc.code not in (401,403,404):raise
    else:raise ValueError('Service operator can access master realm')
    return {'status':'ok','service_operator':True,'resolve_access':True,'master_access_denied':True,'administrative_roles_verified':True}

def ensure_admin_scope(client,client_id):
    scopes=client.request('/admin/realms/resolve/client-scopes')
    matches=[s for s in scopes if s['name']=='kc-admin-api']
    if len(matches)!=1:raise ValueError('Admin API scope absent or ambiguous')
    path='/admin/realms/resolve/clients/'+client_id+'/default-client-scopes'
    if not any(s['id']==matches[0]['id'] for s in client.request(path)):
        client.request(path+'/'+matches[0]['id'],'PUT')


def provision_service():
    settings=service_settings();client=Client();client.login()
    clients=client.request('/admin/realms/resolve/clients?clientId=resolve-operator')
    if not clients:
        client.request('/admin/realms/resolve/clients','POST',{**service_client_config(),'secret':settings['secret']})
        clients=client.request('/admin/realms/resolve/clients?clientId=resolve-operator')
    if len(clients)!=1:raise ValueError('Operator client ambiguous')
    target=clients[0];check_contract(target,service_client_config())
    import hmac
    if not hmac.compare_digest(client.request('/admin/realms/resolve/clients/'+target['id']+'/client-secret')['value'],settings['secret']):raise ValueError('Existing operator secret differs; preserved')
    user=client.request('/admin/realms/resolve/clients/'+target['id']+'/service-account-user')
    management=client.request('/admin/realms/resolve/clients?clientId=realm-management')
    if len(management)!=1:raise ValueError('Realm management client ambiguous')
    role=client.request('/admin/realms/resolve/clients/'+management[0]['id']+'/roles/realm-admin')
    path='/admin/realms/resolve/users/'+user['id']+'/role-mappings/clients/'+management[0]['id']
    assigned=client.request(path)
    if any(r['id']!=role['id'] for r in assigned):raise ValueError('Unexpected operator role assignments')
    if not assigned:client.request(path,'POST',[role])
    ensure_admin_scope(client,target['id'])
    return verify_service()

def bootstrap_rejected():
    probe=Client()
    try:probe.login_bootstrap()
    except urllib.error.HTTPError as exc:
        if exc.code not in (400,401):raise
    else:raise ValueError('Bootstrap authentication still enabled')

def retire_bootstrap():
    result=verify_service()
    if service_settings()['retired']:
        bootstrap_rejected();return {**result,'bootstrap_credentials_rejected':True,'credentials_preserved':True}
    client=Client();client.login_bootstrap()
    users=client.request('/admin/realms/master/users?'+urllib.parse.urlencode({'username':os.environ['KC_BOOTSTRAP_ADMIN_USERNAME'],'exact':'true'}))
    if len(users)!=1 or users[0]['username']!=os.environ['KC_BOOTSTRAP_ADMIN_USERNAME']:raise ValueError('Bootstrap identity ambiguous')
    user=users[0]
    client.request('/admin/realms/master/users/'+user['id'],'PUT',{**user,'enabled':False})
    # Existing record/credentials retained; disabled user cannot authenticate or refresh.
    bootstrap_rejected();verify_service()
    return {**result,'bootstrap_disabled':True,'credentials_preserved':True}


def reconcile_retirement():
    result=verify_service();bootstrap_rejected()
    # Realm-scoped service cannot inspect master enabled state. Report that limit.
    return {**result,'bootstrap_credentials_rejected':True,'disabled_state_verified':False,'credentials_preserved':True}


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

ROTATION_NAME='resolve-rotation-fixture-v1'
KEY_PROVIDER='org.keycloak.keys.KeyProvider'


def rotation_config(realm,old_key,old_provider):
    return {'name':ROTATION_NAME,'parentId':realm,'providerType':KEY_PROVIDER,'providerId':'rsa-generated',
      'config':{'priority':['-100'],'enabled':['true'],'active':['true'],'algorithm':['RS256'],'keySize':['2048']}}


def validate_rotation(fixture,realm):
    config=fixture.get('config',{})
    expected=rotation_config(realm,None,None);expected['config'].pop('priority')
    check_contract(fixture,expected)
    priority=config.get('priority',[])
    if len(priority)!=1:raise ValueError('Invalid rotation priority')
    value=int(priority[0])
    if not -100<=value<2147483647:raise ValueError('Invalid rotation priority')


def rotation_priority(fixture,priority):
    import copy
    if type(priority) is not int or not -100<=priority<2147483647:raise ValueError('Unsafe rotation priority')
    result=copy.deepcopy(fixture);result['config']['priority']=[str(priority)];return result


def rotate_keys(client,action):
    if action not in ('prepare','activate','reset','status'):raise ValueError('Unknown rotation action')
    base='/admin/realms/resolve'
    realm_data=client.request(base);realm=realm_data['id']
    path=base+'/components?'+urllib.parse.urlencode({'parent':realm,'type':KEY_PROVIDER})
    providers=client.request(path);keys=client.request(base+'/keys')
    matches=[p for p in providers if p.get('name')==ROTATION_NAME]
    if len(matches)>1:raise ValueError('Ambiguous rotation fixture')
    if not matches:
        if action!='prepare':raise ValueError('Prepare rotation fixture first')
        old=keys['active']['RS256']
        original=[k for k in keys['keys'] if k['kid']==old]
        if len(original)!=1:raise ValueError('Original signing key ambiguous')
        # Existing providers must win over the fixture at its resting priority.
        if min(int(p.get('config',{}).get('priority',['0'])[0]) for p in providers)<=-100:raise ValueError('Existing priority conflicts')
        client.request(base+'/components','POST',rotation_config(realm,old,original[0]['providerId']))
        providers=client.request(path)
        matches=[p for p in providers if p.get('name')==ROTATION_NAME]
        if len(matches)!=1:raise ValueError('Rotation creation not confirmed')
    fixture=matches[0];validate_rotation(fixture,realm)
    metadata=realm_data.get('attributes',{})
    prefix='resolve.rotation.'
    required={prefix+'version',prefix+'original.kid',prefix+'original.provider',prefix+'fixture'}
    present={k for k in metadata if k.startswith(prefix)}
    if not present and action=='prepare':
        # Explicit prepare may reconcile a prior low-priority creation interrupted before metadata save.
        if fixture['config']['priority']!=['-100']:raise ValueError('Unrecorded fixture must be resting')
        old=keys['active']['RS256']
        original=[k for k in keys['keys'] if k['kid']==old and k['providerId']!=fixture['id']]
        if len(original)!=1:raise ValueError('Original signing key ambiguous')
        metadata={**metadata,prefix+'version':'v1',prefix+'original.kid':old,prefix+'original.provider':original[0]['providerId'],prefix+'fixture':fixture['id']}
        client.request(base,'PUT',{'attributes':metadata})
        metadata=client.request(base).get('attributes',{})
        present={k for k in metadata if k.startswith(prefix)}
    if present!=required or metadata.get(prefix+'version')!='v1' or metadata.get(prefix+'fixture')!=fixture['id']:raise ValueError('Missing or conflicting rotation recovery metadata')
    old=metadata[prefix+'original.kid'];old_provider=metadata[prefix+'original.provider']
    if not any(k['kid']==old and k['providerId']==old_provider for k in keys['keys']):raise ValueError('Original signing key missing')
    before_keys={k['kid'] for k in keys['keys']}
    if action=='activate':
        priority=max(int(p.get('config',{}).get('priority',['0'])[0]) for p in providers if p['id']!=fixture['id'])+100
        client.request(base+'/components/'+fixture['id'],'PUT',rotation_priority(fixture,priority))
    elif action=='reset':
        client.request(base+'/components/'+fixture['id'],'PUT',rotation_priority(fixture,-100))
    keys=client.request(base+'/keys')
    if not before_keys.issubset({k['kid'] for k in keys['keys']}):raise ValueError('Signing key unexpectedly replaced')
    owned=[k for k in keys['keys'] if k['providerId']==fixture['id'] and k.get('algorithm')=='RS256']
    if len(owned)!=1:raise ValueError('Fixture signing key missing or ambiguous')
    active=keys['active']['RS256'];baseline=active==old;fixture_active=active==owned[0]['kid']
    if action=='activate' and not fixture_active:raise ValueError('Rotation did not activate')
    if action=='reset' and not baseline:raise ValueError('Baseline signing key not restored')
    if not any(k['kid']==old for k in keys['keys']):raise ValueError('Original signing key no longer available')
    return {'status':'ok','baseline_restored':baseline,'fixture_active':fixture_active,'old_key_retained':True,'fixture_key_retained':True}


def rotation(action):
    client=Client();client.login_service();return rotate_keys(client,action)


def sp_certificate():
    client=Client();client.login_service();keys=client.request('/admin/realms/resolve/keys')
    matches=[key for key in keys['keys'] if key['kid']==keys['active']['RS256'] and key.get('certificate')]
    if len(matches)!=1:raise ValueError('Active public signing certificate unavailable')
    return {'status':'ok','certificate':matches[0]['certificate']}


if __name__=='__main__':
    try:
        action=sys.argv[1]
        result=sp_certificate() if action=='sp-certificate' else rotation(action.removeprefix('rotation-')) if action.startswith('rotation-') else database() if action=='database' else users() if action=='users' else audience() if action=='audience' else provision_service() if action=='operator-setup' else verify_service() if action=='verify-operator' else retire_bootstrap() if action=='retire-bootstrap' else reconcile_retirement() if action=='reconcile-retirement' else provision(action=='provision')
        print(json.dumps(result))
    except Exception:
        print(json.dumps({'status':'failed','detail':'Identity operator failed; raw data withheld'}));sys.exit(1)
