import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
import psycopg
import pytest
from resolve.app import TenantAccess,TicketCreate
from resolve.store import Store
from test_authorization import auth,headers

def test_identical_retry_returns_original_response_without_duplicate_event(auth):
    c,grant,subject,settings=auth;grant('northstar','customer_admin')
    h={**headers(),'Idempotency-Key':uuid4().hex};body={'title':'Durable retry fixture','severity':'S2'}
    first=c.post('/api/v1/tickets',headers=h,json=body);assert first.status_code==201
    assert c.patch('/api/v1/tickets/'+first.json()['id'],headers=headers(),json={'status':'resolved'}).status_code==200
    second=c.post('/api/v1/tickets',headers=h,json=body)
    assert second.status_code==201 and second.json()==first.json()
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        assert conn.execute('SELECT count(*) FROM outbox_events WHERE ticket_id=%s',(first.json()['id'],)).fetchone()[0]==1
        assert conn.execute("SELECT count(*) FROM audit_events WHERE resource_id=%s AND action='ticket.created'",(first.json()['id'],)).fetchone()[0]==1

def test_conflicting_retry_is_409(auth):
    c,grant,_,_=auth;grant('northstar','customer_member')
    h={**headers(),'Idempotency-Key':uuid4().hex}
    assert c.post('/api/v1/tickets',headers=h,json={'title':'Original'}).status_code==201
    assert c.post('/api/v1/tickets',headers=h,json={'title':'Changed'}).status_code==409

def test_concurrent_retries_create_one_ticket_event_and_audit(auth):
    _,_,subject,settings=auth;store=Store(settings.database_url)
    access=TenantAccess('northstar','https://localhost:8443/auth/realms/resolve',subject,'customer_admin')
    key=uuid4().hex;body=TicketCreate(title='Concurrent '+key,severity='S3')
    with ThreadPoolExecutor(max_workers=6) as pool:
        results=list(pool.map(lambda _:store.create_ticket(access,body,idempotency_key=key),range(6)))
    assert len({str(r['id']) for r in results})==1
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        ticket=results[0]['id']
        assert conn.execute('SELECT count(*) FROM tickets WHERE id=%s',(ticket,)).fetchone()[0]==1
        assert conn.execute('SELECT count(*) FROM outbox_events WHERE ticket_id=%s',(ticket,)).fetchone()[0]==1
        assert conn.execute("SELECT count(*) FROM audit_events WHERE resource_id=%s AND action='ticket.created'",(ticket,)).fetchone()[0]==1

def test_outbox_failure_rolls_back_ticket_and_audit(auth,monkeypatch):
    c,grant,_,_=auth;grant('northstar','customer_admin');title='Rollback '+uuid4().hex
    monkeypatch.setattr(Store,'enqueue_ticket',lambda *a:(_ for _ in ()).throw(RuntimeError('synthetic enqueue failure')))
    response=c.post('/api/v1/tickets',headers=headers(),json={'title':title})
    assert response.status_code==500 and response.json()=={'detail':'Internal service error'}
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        assert conn.execute('SELECT count(*) FROM tickets WHERE title=%s',(title,)).fetchone()[0]==0

def test_idempotency_scope_includes_tenant_and_principal(auth):
    _,_,subject,settings=auth;store=Store(settings.database_url);key=uuid4().hex;body=TicketCreate(title='Scoped retry')
    contexts=[TenantAccess('northstar','issuer',subject,'customer_admin'),TenantAccess('northstar','issuer',subject+'-other','customer_admin'),TenantAccess('cedar','issuer',subject,'customer_admin')]
    values=[store.create_ticket(ctx,body,idempotency_key=key) for ctx in contexts]
    assert len({str(v['id']) for v in values})==3

@pytest.mark.parametrize('key',['','with space','bad/key','x'*129])
def test_invalid_idempotency_key_is_rejected(auth,key):
    c,grant,_,_=auth;grant('northstar','customer_admin')
    assert c.post('/api/v1/tickets',headers={**headers(),'Idempotency-Key':key},json={'title':'Invalid key'}).status_code==422

def test_duplicate_idempotency_headers_are_rejected(auth):
    c,grant,_,_=auth;grant('northstar','customer_admin')
    h=[*headers().items(),('Idempotency-Key','one'),('Idempotency-Key','two')]
    assert c.post('/api/v1/tickets',headers=h,json={'title':'Ambiguous key'}).status_code==400

def test_outbox_payload_is_minimal_and_rls_is_enforced(auth):
    c,grant,_,settings=auth;grant('northstar','customer_admin')
    result=c.post('/api/v1/tickets',headers=headers(),json={'title':'Not in event','description':'Private fixture body','severity':'S1'}).json()
    with Store(settings.database_url).tenant('northstar') as conn:
        event=conn.execute('SELECT payload FROM outbox_events WHERE ticket_id=%s',(result['id'],)).fetchone()['payload']
        assert set(event)=={'event_id','event_type','tenant_id','ticket_id','severity','status','occurred_at'}
        assert event['tenant_id']=='northstar' and event['ticket_id']==result['id']
    with Store(settings.database_url).tenant('cedar') as conn:
        assert conn.execute('SELECT id FROM outbox_events WHERE ticket_id=%s',(result['id'],)).fetchall()==[]
    with psycopg.connect(settings.database_url) as conn:
        assert conn.execute('SELECT id FROM outbox_events').fetchall()==[]


@pytest.mark.parametrize('payload',[{}, {'event_id':None}, {'event_id':'wrong'}])
def test_database_rejects_incomplete_event_payload(auth,payload):
    from psycopg.types.json import Jsonb
    _,_,_,settings=auth
    with pytest.raises(psycopg.errors.CheckViolation):
        with Store(settings.database_url).tenant('northstar') as conn:
            ticket=conn.execute("INSERT INTO tickets(tenant_id,title,severity) VALUES ('northstar','Constraint rollback fixture','S3') RETURNING id").fetchone()['id']
            conn.execute("INSERT INTO outbox_events(id,tenant_id,ticket_id,event_type,payload) VALUES (%s,'northstar',%s,'ticket.created',%s)",(uuid4(),ticket,Jsonb(payload)))
            # Roll back even when the expected constraint is missing.
            conn.rollback()

def test_idempotency_rows_are_actor_scoped_and_immutable(auth):
    _,_,subject,settings=auth;store=Store(settings.database_url)
    owner=TenantAccess('northstar','issuer',subject,'customer_admin')
    other=TenantAccess('northstar','issuer',subject+'-other','customer_admin')
    ticket=store.create_ticket(owner,TicketCreate(title='Private retry snapshot'),idempotency_key=uuid4().hex)
    with store.tenant(owner) as conn:
        assert len(conn.execute('SELECT key_hash FROM ticket_idempotency WHERE ticket_id=%s',(ticket['id'],)).fetchall())==1
    with store.tenant(other) as conn:
        assert conn.execute('SELECT key_hash FROM ticket_idempotency WHERE ticket_id=%s',(ticket['id'],)).fetchall()==[]
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with store.tenant(owner) as conn:conn.execute('DELETE FROM ticket_idempotency WHERE ticket_id=%s',(ticket['id'],))
