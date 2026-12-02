import os
import psycopg
import pytest
import redis
from test_authorization import auth, headers


def profile_payload(c):
    p=c.get('/api/v1/organization',headers=headers()).json()
    return {k:p[k] for k in ('display_name','timezone','default_severity','version')}

@pytest.mark.parametrize('role',['customer_member','support_engineer'])
def test_onboarding_requires_admin(auth,role):
    c,grant,_,_=auth;grant('northstar',role)
    h=headers(reason='Synthetic denied onboarding check')
    for method,path,body in [('GET','',None),('PUT','/profile',{}),('POST','/accept',{'version':1}),('GET','/handoff',None)]:
        assert c.request(method,'/api/v1/onboarding'+path,headers=h,json=body).status_code==403


def test_onboarding_roundtrip_version_invalidation_and_isolation(auth):
    c,grant,subject,_=auth;grant('northstar','customer_admin')
    p=profile_payload(c)
    result=c.put('/api/v1/onboarding/profile',headers=headers(),json=p)
    assert result.status_code==200
    state=result.json();version=state['organization']['version']
    assert state['confirmed_version']==version and not state['accepted']
    assert c.post('/api/v1/onboarding/accept',headers=headers(),json={'version':version-1}).status_code==409
    accepted=c.post('/api/v1/onboarding/accept',headers=headers(),json={'version':version})
    assert accepted.status_code==200 and accepted.json()['accepted']
    handoff=c.get('/api/v1/onboarding/handoff',headers=headers())
    assert handoff.status_code==200 and handoff.json()['tenant_id']=='northstar'
    assert handoff.json()['exercise_credit'] is False
    assert c.get('/api/v1/onboarding',headers=headers('cedar')).status_code==403
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        assert conn.execute("SELECT count(*) FROM audit_events WHERE actor_subject=%s AND action='onboarding.accepted'",(subject,)).fetchone()[0]==1
    assert c.put('/api/v1/organization',headers=headers(),json=profile_payload(c)).status_code==200
    assert not c.get('/api/v1/onboarding',headers=headers()).json()['accepted']
    assert c.get('/api/v1/onboarding/handoff',headers=headers()).status_code==409


def test_failed_dependency_is_saved_as_failed_acceptance(auth,monkeypatch):
    c,grant,_,_=auth;grant('cedar','customer_admin')
    confirmed=c.put('/api/v1/onboarding/profile',headers=headers(),json=profile_payload(c))
    assert confirmed.status_code==200
    version=confirmed.json()['organization']['version']
    monkeypatch.setattr(redis.Redis,'ping',lambda self:False)
    result=c.post('/api/v1/onboarding/accept',headers=headers(),json={'version':version})
    assert result.status_code==200
    assert not result.json()['accepted']
    assert result.json()['checks']['Redis'] is False
    assert c.get('/api/v1/onboarding/handoff',headers=headers()).status_code==409


def test_onboarding_rejects_unknown_fields_and_stale_profile(auth):
    c,grant,_,_=auth;grant('northstar','customer_admin')
    p=profile_payload(c)
    assert c.put('/api/v1/onboarding/profile',headers=headers(),json={**p,'tenant_id':'cedar'}).status_code==422
    assert c.post('/api/v1/onboarding/accept',headers=headers(),json={'version':p['version'],'accepted':True}).status_code==422
    assert c.put('/api/v1/onboarding/profile',headers=headers(),json=p).status_code==200
    assert c.put('/api/v1/onboarding/profile',headers=headers(),json=p).status_code==409


def test_onboarding_database_boundary_and_accepted_constraint(auth):
    c,grant,_,settings=auth;grant('northstar','customer_admin')
    assert c.put('/api/v1/onboarding/profile',headers=headers(),json=profile_payload(c)).status_code==200
    with psycopg.connect(settings.database_url) as conn:
        assert conn.execute('SELECT tenant_id FROM onboarding_state').fetchall()==[]
        conn.execute("SELECT set_config('app.tenant_id','cedar',true)")
        assert conn.execute("SELECT tenant_id FROM onboarding_state WHERE tenant_id='northstar'").fetchall()==[]
    with psycopg.connect(settings.database_url) as conn:
        conn.execute("SELECT set_config('app.tenant_id','northstar',true)")
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute("UPDATE onboarding_state SET accepted=true,accepted_version=NULL,checks='{}',checked_at=now()")


def test_profile_audit_failure_rolls_back_confirmation(auth):
    c,grant,_,_=auth;grant('northstar','customer_admin');before=profile_payload(c)
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL'],autocommit=True) as conn:
        assert conn.execute('SELECT current_database()').fetchone()[0]=='resolve_test'
        conn.execute("CREATE FUNCTION onboarding_test_fail() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.action='onboarding.profile_confirmed' THEN RAISE EXCEPTION 'synthetic audit failure'; END IF; RETURN NEW; END $$")
        conn.execute('CREATE TRIGGER onboarding_test_failure BEFORE INSERT ON audit_events FOR EACH ROW EXECUTE FUNCTION onboarding_test_fail()')
        try:
            assert c.put('/api/v1/onboarding/profile',headers=headers(),json=before).status_code==503
            assert profile_payload(c)==before
        finally:
            conn.execute('DROP TRIGGER onboarding_test_failure ON audit_events')
            conn.execute('DROP FUNCTION onboarding_test_fail()')


def test_acceptance_requires_confirmation_of_current_version(auth):
    c,grant,_,_=auth;grant('northstar','customer_admin')
    changed=c.put('/api/v1/organization',headers=headers(),json=profile_payload(c)).json()
    assert c.post('/api/v1/onboarding/accept',headers=headers(),json={'version':changed['version']}).status_code==409


def test_bootstrap_and_anonymous_cannot_onboard():
    from fastapi.testclient import TestClient
    from resolve.app import create_app
    from resolve.config import Settings
    with TestClient(create_app(Settings.from_env())) as c:
        assert c.get('/api/v1/onboarding').status_code==401
        h={'Authorization':'Bearer '+os.environ['NORTHSTAR_TOKEN']}
        assert c.get('/api/v1/onboarding',headers=h).status_code==403
        assert c.post('/api/v1/onboarding/accept',headers=h,json={'version':1}).status_code==403
