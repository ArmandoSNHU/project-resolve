import os
from uuid import uuid4
import psycopg
import pytest
from test_authorization import auth,headers
from resolve.store import Store

@pytest.fixture
def keys(auth):
    yield auth
    _,_,subject,_=auth
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        conn.execute('DELETE FROM integration_keys WHERE created_by_subject=%s',(subject,))

def issue(c,scopes=None):
    r=c.post('/api/v1/api-keys',headers=headers(),json={'name':'Synthetic integration','scopes':scopes or ['tickets:read','tickets:write'],'ttl_seconds':300})
    assert r.status_code==201
    return r.json()

def kh(key):return {'X-Resolve-API-Key':key['key']}

def test_key_is_disclosed_once_and_storage_is_hash_only(keys):
    c,grant,_,_=keys;grant('northstar','customer_admin');key=issue(c)
    assert key['key'].startswith('rslv_')
    listing=c.get('/api/v1/api-keys',headers=headers());assert listing.status_code==200
    assert all('key' not in row and 'secret_hash' not in row for row in listing.json())
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        row=conn.execute('SELECT row_to_json(k) FROM integration_keys k WHERE id=%s',(key['id'],)).fetchone()[0]
        assert key['key'] not in str(row) and len(row['secret_hash'])==64

def test_scoped_key_reads_writes_idempotently_and_never_changes_tenant(keys):
    c,grant,_,_=keys;grant('northstar','customer_admin');key=issue(c);h=kh(key)
    assert c.get('/api/v1/tickets',headers=h).status_code==200
    assert c.get('/api/v1/tickets',headers={**h,'X-Resolve-Tenant':'cedar'}).status_code==403
    assert c.post('/api/v1/tickets',headers=h,json={'title':'Missing key'}).status_code==400
    h['Idempotency-Key']=uuid4().hex
    first=c.post('/api/v1/tickets',headers=h,json={'title':'Integration principal'})
    second=c.post('/api/v1/tickets',headers=h,json={'title':'Integration principal'})
    assert first.status_code==201 and first.json()==second.json()
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        assert conn.execute("SELECT actor_role,actor_subject FROM audit_events WHERE resource_id=%s AND action='ticket.created'",(first.json()['id'],)).fetchone()==('integration',key['id'])

@pytest.mark.parametrize('path',['/api/v1/me','/api/v1/organization','/api/v1/onboarding','/api/v1/api-keys','/api/v1/services','/api/v1/integration'])
def test_key_cannot_access_other_authorities(keys,path):
    c,grant,_,_=keys;grant('northstar','customer_admin');key=issue(c)
    assert c.get(path,headers=kh(key)).status_code==403

def test_read_only_key_and_ambiguous_authentication(keys):
    c,grant,_,_=keys;grant('northstar','customer_admin');key=issue(c,['tickets:read'])
    assert c.get('/api/v1/tickets',headers=kh(key)).status_code==200
    assert c.post('/api/v1/tickets',headers={**kh(key),'Idempotency-Key':uuid4().hex},json={'title':'Denied write'}).status_code==403
    assert c.get('/api/v1/tickets',headers={**kh(key),**headers()}).status_code==400
    assert c.get('/api/v1/tickets',headers=[('X-Resolve-API-Key',key['key']),('X-Resolve-API-Key',key['key'])]).status_code==400

def test_revocation_and_expiry_are_checked_on_each_request(keys):
    c,grant,_,_=keys;grant('northstar','customer_admin');key=issue(c)
    assert c.delete('/api/v1/api-keys/'+key['id'],headers=headers()).status_code==204
    assert c.delete('/api/v1/api-keys/'+key['id'],headers=headers()).status_code==204
    assert c.get('/api/v1/tickets',headers=kh(key)).status_code==401
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        assert conn.execute("SELECT count(*) FROM audit_events WHERE resource_id=%s AND action='api_key.revoked'",(key['id'],)).fetchone()[0]==1
    expired=issue(c)
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        conn.execute("UPDATE integration_keys SET created_at=now()-interval '2 days',expires_at=now()-interval '1 day' WHERE id=%s",(expired['id'],))
    assert c.get('/api/v1/tickets',headers=kh(expired)).status_code==401

@pytest.mark.parametrize('role',['customer_member','support_engineer'])
def test_only_customer_admin_can_manage_keys(keys,role):
    c,grant,_,_=keys;grant('northstar',role);h=headers(reason='Synthetic permission verification')
    assert c.get('/api/v1/api-keys',headers=h).status_code==403
    assert c.post('/api/v1/api-keys',headers=h,json={'name':'Denied','scopes':['tickets:read']}).status_code==403
    assert c.delete('/api/v1/api-keys/'+str(uuid4()),headers=h).status_code==403

def test_invalid_key_and_scope_and_expiry_are_rejected(keys):
    c,grant,_,_=keys;grant('northstar','customer_admin')
    for body in [{'name':'Bad','scopes':['admin']},{'name':'Bad','scopes':[]},{'name':'Bad','scopes':['tickets:read','tickets:read']},{'name':'Bad','scopes':['tickets:read'],'ttl_seconds':0}]:
        assert c.post('/api/v1/api-keys',headers=headers(),json=body).status_code==422
    for token in ['wrong','rslv_'+uuid4().hex+'.'+'a'*43]:
        assert c.get('/api/v1/tickets',headers={'X-Resolve-API-Key':token}).status_code==401


def test_key_limit_and_tenant_isolated_revocation(keys):
    c,grant,_,_=keys;grant('northstar','customer_admin');key=issue(c)
    grant('cedar','customer_admin')
    assert c.delete('/api/v1/api-keys/'+key['id'],headers=headers('cedar')).status_code==204
    assert c.get('/api/v1/tickets',headers=kh(key)).status_code==200
    assert c.get('/api/v1/api-keys',headers=headers('cedar')).json()==[]
    for _ in range(19):
        assert c.post('/api/v1/api-keys',headers=headers('northstar'),json={'name':'Bounded fixture','scopes':['tickets:read']}).status_code==201
    assert c.post('/api/v1/api-keys',headers=headers('northstar'),json={'name':'Limit','scopes':['tickets:read']}).status_code==409
    assert c.delete('/api/v1/api-keys/'+key['id'],headers=headers('northstar')).status_code==204
    assert c.post('/api/v1/api-keys',headers=headers('northstar'),json={'name':'Replacement','scopes':['tickets:read']}).status_code==201


def test_key_hash_tampering_and_database_privileges(keys):
    c,grant,_,settings=keys;grant('northstar','customer_admin');key=issue(c)
    token=key['key'];tampered=token[:-1]+('A' if token[-1]!='A' else 'B')
    assert c.get('/api/v1/tickets',headers={'X-Resolve-API-Key':tampered}).status_code==401
    with psycopg.connect(settings.database_url) as conn:
        assert conn.execute('SELECT id FROM integration_keys').fetchall()==[]
    with Store(settings.database_url).tenant('cedar') as conn:
        assert conn.execute('SELECT id FROM integration_keys WHERE id=%s',(key['id'],)).fetchall()==[]
    for query in ['DELETE FROM integration_keys WHERE id=%s',"UPDATE integration_keys SET scopes=ARRAY['tickets:write'] WHERE id=%s"]:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with Store(settings.database_url).tenant('northstar') as conn:conn.execute(query,(key['id'],))
