"""Fixed synthetic SAML broker provisioning; never changes existing identities."""
import urllib.parse

ALIAS='enterprise-saml'
USER='cedar-federated'
IDP='https://localhost:8443/idp/realms/enterprise'
SP='https://localhost:8443/auth/realms/resolve'


def broker_config(certificate):
    return {'alias':ALIAS,'displayName':'Cedar enterprise SAML','providerId':'saml','enabled':True,'trustEmail':False,'storeToken':False,'linkOnly':False,'firstBrokerLoginFlowAlias':'first broker login','config':{
        'entityId':SP,'idpEntityId':IDP,'singleSignOnServiceUrl':IDP+'/protocol/saml','singleLogoutServiceUrl':IDP+'/protocol/saml',
        'validateSignature':'true','wantAssertionsSigned':'true','wantAuthnRequestsSigned':'true','signatureAlgorithm':'RSA_SHA256',
        'signingCertificate':certificate,'useMetadataDescriptorUrl':'false','postBindingAuthnRequest':'true','postBindingResponse':'true','postBindingLogout':'true',
        'backchannelSupported':'false','principalType':'SUBJECT','nameIDPolicyFormat':'urn:oasis:names:tc:SAML:1.1:nameid-format:unspecified','syncMode':'IMPORT','allowedClockSkew':'0'}}


def validate_broker(value,certificate):
    expected=broker_config(certificate)
    for key,wanted in expected.items():
        if key=='config':
            if any(value.get('config',{}).get(k)!=v for k,v in wanted.items()):raise ValueError('Existing broker config differs')
        elif value.get(key)!=wanted:raise ValueError('Existing broker policy differs')


def validate_links(value):
    if len(value)!=1 or value[0].get('identityProvider')!=ALIAS or value[0].get('userId')!=USER or value[0].get('userName')!=USER:raise ValueError('Existing federated account link differs')


def provision(certificate):
    import os
    import psycopg
    from psycopg.conninfo import conninfo_to_dict
    from identity_operator import Client,ensure_profile
    client=Client();client.login_service()
    base='/admin/realms/resolve'
    brokers=client.request(base+'/identity-provider/instances')
    found=[item for item in brokers if item['alias']==ALIAS]
    if not found:
        client.request(base+'/identity-provider/instances','POST',broker_config(certificate))
    elif len(found)!=1:raise ValueError('Ambiguous broker')
    validate_broker(client.request(base+'/identity-provider/instances/'+ALIAS),certificate)
    ensure_profile(client)
    path=base+'/users?'+urllib.parse.urlencode({'username':USER,'exact':'true'})
    users=client.request(path)
    if not users:
        client.request(base+'/users','POST',{'username':USER,'enabled':True,'firstName':'Synthetic','lastName':'Federated Cedar','email':USER+'@resolve.invalid','emailVerified':True,'attributes':{'resolve.fixture':['v1']},'requiredActions':[]})
        users=client.request(path)
    if len(users)!=1:raise ValueError('Ambiguous fixture')
    user=users[0]
    if user.get('username')!=USER or not user.get('enabled') or user.get('attributes',{}).get('resolve.fixture')!=['v1']:raise ValueError('Existing fixture differs')
    subject=user['id'];userpath=base+'/users/'+subject
    if client.request(userpath+'/credentials'):raise ValueError('Existing fixture has local credentials')
    links=client.request(userpath+'/federated-identity')
    if not links:
        client.request(userpath+'/federated-identity/'+ALIAS,'POST',{'identityProvider':ALIAS,'userId':USER,'userName':USER})
        links=client.request(userpath+'/federated-identity')
    validate_links(links)
    settings=conninfo_to_dict(os.environ['ADMIN_DATABASE_URL']);settings['dbname']='resolve'
    with psycopg.connect(**settings) as conn:
        rows=conn.execute('SELECT tenant_id,role,active FROM memberships WHERE issuer=%s AND subject=%s',(SP,subject)).fetchall()
        if rows and rows!=[('cedar','customer_member',True)]:raise ValueError('Existing membership differs')
        if not rows:conn.execute("INSERT INTO memberships (issuer,subject,tenant_id,role) VALUES (%s,%s,'cedar','customer_member')",(SP,subject))
    return {'status':'ok','signed_broker_verified':True,'passwordless_fixture':True,'cedar_only_membership':True,'existing_credentials_preserved':True}


def drill(client,action,good=None,bad=None):
    if action not in ('prepare','mismatch','reset','status'):raise ValueError('Unknown SAML drill action')
    base='/admin/realms/resolve';path=base+'/identity-provider/instances/'+ALIAS
    realm=client.request(base);attributes=realm.get('attributes',{})
    names=('resolve.saml.version','resolve.saml.goodCertificate','resolve.saml.badCertificate')
    broker=client.request(path)
    present=[name in attributes for name in names]
    if not any(present):
        if action!='prepare' or not good or not bad or good==bad:raise ValueError('Prepare SAML recovery first')
        validate_broker(broker,good)
        attributes.update(dict(zip(names,('v1',good,bad))))
        realm['attributes']=attributes;client.request(base,'PUT',realm)
        attributes=client.request(base)['attributes']
    if not all(name in attributes for name in names) or attributes[names[0]]!='v1':raise ValueError('Incomplete SAML recovery metadata')
    saved_good,saved_bad=(attributes[name] for name in names[1:])
    if not saved_good or not saved_bad or saved_good==saved_bad:raise ValueError('Invalid SAML recovery metadata')
    if action=='prepare' and (good!=saved_good or bad!=saved_bad):raise ValueError('Recovery material differs')
    current=broker.get('config',{}).get('signingCertificate')
    if current not in (saved_good,saved_bad):raise ValueError('Unrecognized broker certificate; preserved')
    validate_broker(broker,current)
    if action in ('mismatch','reset'):
        wanted=saved_bad if action=='mismatch' else saved_good
        broker['config']['signingCertificate']=wanted;client.request(path,'PUT',broker)
        validate_broker(client.request(path),wanted)
        current=wanted
    return {'status':'ok','recovery_recorded':True,'signature_validation':True,'mismatch_active':current==saved_bad,'baseline_restored':current==saved_good}


def logout_patch(value):
    import copy
    if value.get('clientId')!=SP or value.get('protocol')!='saml' or not value.get('enabled'):raise ValueError('Unexpected SAML client')
    attributes=value.get('attributes',{})
    for key in ('saml.client.signature','saml.server.signature','saml.assertion.signature'):
        if attributes.get(key)!='true':raise ValueError('Signature policy differs')
    key='saml_single_logout_service_url_post';endpoint=SP+'/broker/'+ALIAS+'/endpoint'
    if attributes.get(key) not in (None,endpoint):raise ValueError('Existing logout endpoint differs')
    result=copy.deepcopy(value);result['attributes'][key]=endpoint
    return result


def repair_logout():
    import json
    from pathlib import Path
    from identity_operator import Client,NoRedirect
    import urllib.request
    class IdpClient(Client):
        def request(self,path,method='GET',data=None,form=False):
            # Dedicated fixed IdP origin; never modify the primary realm.
            headers={}
            if self.token:headers['Authorization']='Bearer '+self.token
            if data is not None:
                data=urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
                headers['Content-Type']='application/x-www-form-urlencoded' if form else 'application/json'
            request=urllib.request.Request('http://federation:8080/idp'+path,data=data,headers=headers,method=method)
            with self.opener.open(request,timeout=5) as response:
                raw=response.read(1048577)
                if len(raw)>1048576:raise ValueError('Oversize response')
                return json.loads(raw) if raw else None
    client=IdpClient();secret=Path('/operator/recovery.env').read_text().strip().split('=',1)[1]
    result=client.request('/realms/master/protocol/openid-connect/token','POST',{'grant_type':'client_credentials','client_id':'resolve-federation-recovery-v1','client_secret':secret},True)
    client.token=result['access_token']
    path='/admin/realms/enterprise/clients'
    rows=client.request(path+'?'+urllib.parse.urlencode({'clientId':SP}))
    if len(rows)!=1:raise ValueError('SAML client ambiguous')
    target=path+'/'+rows[0]['id'];expected=logout_patch(rows[0])
    client.request(target,'PUT',expected)
    actual=client.request(target)
    if actual['attributes'].get('saml_single_logout_service_url_post')!=expected['attributes']['saml_single_logout_service_url_post']:raise ValueError('Logout endpoint not saved')
    temporary=client.request('/admin/realms/master/clients?clientId=resolve-federation-recovery-v1')
    if len(temporary)!=1:raise ValueError('Temporary recovery client ambiguous')
    # Delete only the newly created temporary recovery client, never an existing fixture.
    client.request('/admin/realms/master/clients/'+temporary[0]['id'],'DELETE')
    try:
        client.request('/realms/master/protocol/openid-connect/token','POST',{'grant_type':'client_credentials','client_id':'resolve-federation-recovery-v1','client_secret':secret},True)
    except urllib.error.HTTPError as error:
        if error.code not in (400,401):raise
    else:raise ValueError('Temporary recovery authentication remains enabled')
    return {'status':'ok','logout_endpoint_repaired':True,'temporary_recovery_client_removed':True,'retained_fixture_credentials_preserved':True}
