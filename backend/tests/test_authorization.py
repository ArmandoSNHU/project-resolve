import os
from dataclasses import replace
from uuid import uuid4
import psycopg
import pytest
from fastapi.testclient import TestClient
from resolve.app import create_app
from resolve.config import Settings
from resolve.identity import Validator,ISSUER
from resolve.store import Store

@pytest.fixture
def auth(monkeypatch):
    subject='test-'+uuid4().hex
    monkeypatch.setattr(Validator,'validate',lambda self,token:{'iss':ISSUER,'sub':subject,'preferred_username':'synthetic'})
    monkeypatch.setattr(Validator,'ready',lambda self:True)
    settings=replace(Settings.from_env(),bootstrap_enabled=False,auth_mode='oidc')
    client=TestClient(create_app(settings))
    def grant(tenant,role,active=True):
        with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
            conn.execute('INSERT INTO memberships (issuer,subject,tenant_id,role,active) VALUES (%s,%s,%s,%s,%s) ON CONFLICT (issuer,subject,tenant_id) DO UPDATE SET role=excluded.role,active=excluded.active',(ISSUER,subject,tenant,role,active))
    yield client,grant,subject,settings
    client.close()
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:conn.execute('DELETE FROM memberships WHERE subject=%s',(subject,))

def headers(tenant=None,reason=None):
    value={'Authorization':'Bearer test-token'}
    if tenant:value['X-Resolve-Tenant']=tenant
    if reason:value['X-Resolve-Support-Reason']=reason
    return value

def test_no_membership_and_tenant_selection(auth):
    c,grant,sub,_=auth
    assert c.get('/api/v1/me',headers=headers()).json()['memberships']==[]
    assert c.get('/api/v1/tickets',headers=headers()).status_code==403
    grant('northstar','customer_member')
    assert c.get('/api/v1/tickets',headers=headers()).status_code==200
    assert c.get('/api/v1/tickets',headers=headers('cedar')).status_code==403
    grant('cedar','customer_admin')
    assert c.get('/api/v1/tickets',headers=headers()).status_code==400
    assert c.get('/api/v1/tickets',headers=headers('cedar')).status_code==200
    grant('cedar','customer_admin',False)
    assert c.get('/api/v1/tickets',headers=headers('cedar')).status_code==403

@pytest.mark.parametrize('role,create_status,update_status,save_status',[('customer_member',201,403,403),('customer_admin',201,200,200),('support_engineer',403,200,403)])
def test_role_matrix_and_actor_audit(auth,role,create_status,update_status,save_status):
    c,grant,sub,_=auth;grant('northstar','customer_admin')
    ticket=c.post('/api/v1/tickets',headers=headers(),json={'title':'Role matrix fixture'}).json()
    grant('northstar',role);h=headers(reason='Synthetic support investigation')
    assert c.post('/api/v1/tickets',headers=h,json={'title':'Role create fixture'}).status_code==create_status
    assert c.patch('/api/v1/tickets/'+ticket['id'],headers=h,json={'status':'investigating'}).status_code==update_status
    profile=c.get('/api/v1/organization',headers=h).json()
    payload={k:profile[k] for k in ['display_name','timezone','default_severity','version']}
    assert c.put('/api/v1/organization',headers=h,json=payload).status_code==save_status
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        actors=conn.execute('SELECT actor_issuer,actor_subject,actor_role FROM audit_events WHERE resource_id=%s',(ticket['id'],)).fetchall()
        assert actors and all(a[0]==ISSUER and a[1]==sub for a in actors)

@pytest.mark.parametrize('reason',[None,'short','line\nbreak is invalid','\tSynthetic reason here'])
def test_support_requires_reason(auth,reason):
    c,grant,_,_=auth;grant('northstar','support_engineer')
    assert c.get('/api/v1/tickets',headers=headers(reason=reason)).status_code==400

def test_support_audit_failure_denies_response(auth,monkeypatch):
    c,grant,_,_=auth;grant('northstar','support_engineer')
    def failed(*args):raise psycopg.OperationalError('test failure')
    monkeypatch.setattr(Store,'audit_support',failed)
    assert c.get('/api/v1/tickets',headers=headers(reason='Synthetic support investigation')).status_code==503

def test_membership_rls_and_write_privilege(auth):
    c,grant,sub,settings=auth;grant('northstar','customer_member')
    with psycopg.connect(settings.database_url) as conn:
        assert conn.execute('SELECT * FROM memberships').fetchall()==[]
        conn.execute("SELECT set_config('app.subject',%s,true),set_config('app.issuer',%s,true)",(sub,ISSUER))
        assert len(conn.execute('SELECT * FROM memberships').fetchall())==1
        with pytest.raises(psycopg.errors.InsufficientPrivilege):conn.execute('UPDATE memberships SET active=false')

def test_ambiguous_auth_mode_rejected(monkeypatch):
    monkeypatch.setenv('RESOLVE_AUTH_MODE','oidc');monkeypatch.setenv('RESOLVE_BOOTSTRAP_ENABLED','true')
    with pytest.raises(ValueError):Settings.from_env()

def test_oidc_rejects_bootstrap_and_reports_identity_outage(monkeypatch):
    from resolve.identity import IdentityUnavailable
    settings=replace(Settings.from_env(),bootstrap_enabled=False,auth_mode='oidc')
    with TestClient(create_app(settings)) as c:
        assert c.get('/api/v1/me',headers={'Authorization':'Bearer '+settings.northstar_token}).status_code==401
        def unavailable(*args):raise IdentityUnavailable()
        monkeypatch.setattr(Validator,'validate',unavailable)
        assert c.get('/api/v1/me',headers=headers()).status_code==503
        monkeypatch.setattr(Validator,'ready',lambda self:False)
        assert c.get('/health/ready').status_code==503
        assert c.get('/health/live').status_code==200

def test_settings_representation_omits_secrets():
    settings=Settings.from_env()
    assert settings.northstar_token not in repr(settings)
    assert settings.cedar_token not in repr(settings)
    assert settings.database_url not in repr(settings)

def test_oidc_claim_cannot_impersonate_bootstrap(auth,monkeypatch):
    c,grant,subject,_=auth
    monkeypatch.setattr(Validator,'validate',lambda self,token:{'iss':ISSUER,'sub':subject,'bootstrap_tenant':'northstar'})
    assert c.get('/api/v1/tickets',headers=headers()).status_code==403
    me=c.get('/api/v1/me',headers=headers()).json()
    assert me['auth_mode']=='oidc' and me['memberships']==[]

def test_public_auth_config_is_minimal():
    with TestClient(create_app(Settings.from_env())) as c:
        assert c.get('/api/v1/auth-config').json()=={'mode':'bootstrap'}
