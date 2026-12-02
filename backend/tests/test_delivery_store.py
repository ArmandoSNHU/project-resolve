import os,hashlib
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
import psycopg
from psycopg.conninfo import make_conninfo
import pytest
from resolve.delivery_store import DeliveryStore,ReceiptStore,ReceiptConflict
from resolve.store import Store
from resolve.app import TicketCreate
from resolve.webhook_protocol import encode_event

@pytest.fixture
def delivery():
 admin=os.environ['ADMIN_DATABASE_URL'];tenant='delivery-'+uuid4().hex
 with psycopg.connect(admin) as conn:
  assert conn.execute('SELECT current_database()').fetchone()[0]=='resolve_test'
  for role in ['resolve_worker','resolve_receiver']:
   conn.execute(psycopg.sql.SQL('ALTER ROLE {} LOGIN PASSWORD {}').format(psycopg.sql.Identifier(role),psycopg.sql.Literal('test-only-delivery-password-0000000001')))
  conn.execute("INSERT INTO organizations(tenant_id,display_name) VALUES (%s,'Synthetic delivery tenant')",(tenant,))
  conn.execute('INSERT INTO webhook_subscriptions(tenant_id,enabled) VALUES (%s,true)',(tenant,))
 worker=DeliveryStore(make_conninfo(admin,user='resolve_worker',password='test-only-delivery-password-0000000001'))
 receiver=ReceiptStore(make_conninfo(admin,user='resolve_receiver',password='test-only-delivery-password-0000000001'))
 ticket=Store(os.environ['DATABASE_URL']).create_ticket(tenant,TicketCreate(title='Delivery state fixture'))
 yield worker,receiver,tenant,admin
 with psycopg.connect(admin) as conn:
  for table in ['webhook_receipts','webhook_deliveries','webhook_subscriptions','audit_events','ticket_idempotency','outbox_events','tickets','organizations']:
   conn.execute(psycopg.sql.SQL('DELETE FROM {} WHERE tenant_id=%s').format(psycopg.sql.Identifier(table)),(tenant,))

def test_discovery_claim_and_ack_are_durable_and_idempotent(delivery):
 w,r,tenant,admin=delivery
 assert w.discover()==1;assert w.discover()==0
 with ThreadPoolExecutor(max_workers=4) as pool:claims=list(pool.map(lambda _:w.claim(),range(4)))
 claimed=[x for x in claims if x];assert len(claimed)==1
 job=claimed[0];assert job['attempts']==1 and job['tenant_id']==tenant
 assert w.finish(job['event_id'],uuid4(),True,'accepted') is False
 assert w.finish(job['event_id'],job['lease_token'],True,'accepted') is True
 assert w.claim() is None
 with psycopg.connect(admin) as conn:assert conn.execute('SELECT status,attempts FROM webhook_deliveries WHERE tenant_id=%s',(tenant,)).fetchone()==('delivered',1)

def test_expired_lease_can_be_reclaimed_but_old_completion_is_rejected(delivery):
 w,_,tenant,admin=delivery;w.discover();first=w.claim()
 with psycopg.connect(admin) as conn:conn.execute("UPDATE webhook_deliveries SET lease_until=now()-interval '1 second' WHERE tenant_id=%s",(tenant,))
 second=w.claim();assert second['attempts']==2 and second['lease_token']!=first['lease_token']
 assert not w.finish(first['event_id'],first['lease_token'],True,'accepted')
 assert w.finish(second['event_id'],second['lease_token'],True,'accepted')

def test_retries_are_bounded_and_dead_letters_do_not_auto_restart(delivery):
 w,_,tenant,admin=delivery;w.discover()
 for attempt in range(1,6):
  job=w.claim();assert job['attempts']==attempt
  assert w.finish(job['event_id'],job['lease_token'],False,'http_503')
  assert w.claim() is None
  with psycopg.connect(admin) as conn:conn.execute("UPDATE webhook_deliveries SET next_attempt_at=now()-interval '1 second' WHERE tenant_id=%s",(tenant,))
 with psycopg.connect(admin) as conn:assert conn.execute('SELECT status,attempts,last_result FROM webhook_deliveries WHERE tenant_id=%s',(tenant,)).fetchone()==('dead',5,'http_503')
 assert w.claim() is None

def test_disabled_subscription_cannot_be_discovered_or_claimed(delivery):
 w,_,tenant,admin=delivery
 with psycopg.connect(admin) as conn:conn.execute('UPDATE webhook_subscriptions SET enabled=false WHERE tenant_id=%s',(tenant,))
 assert w.discover()==0
 with psycopg.connect(admin) as conn:conn.execute('UPDATE webhook_subscriptions SET enabled=true WHERE tenant_id=%s',(tenant,))
 assert w.discover()==1
 with psycopg.connect(admin) as conn:conn.execute('UPDATE webhook_subscriptions SET enabled=false WHERE tenant_id=%s',(tenant,))
 assert w.claim() is None

def test_receiver_deduplicates_and_rejects_changed_event(delivery):
 w,r,_,_=delivery;w.discover();job=w.claim();event=job['payload'];digest=hashlib.sha256(encode_event(event)).hexdigest()
 with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(lambda _:r.accept(event,digest),range(4)))
 assert results.count('accepted')==1 and results.count('duplicate')==3
 with pytest.raises(ReceiptConflict):r.accept(event,'0'*64)

def test_roles_cannot_read_credentials_or_modify_customer_data(delivery):
 w,r,tenant,_=delivery
 for url in [w.database_url,r.database_url]:
  for query in ['SELECT secret_hash FROM integration_keys','SELECT * FROM tickets',"UPDATE organizations SET display_name='Unauthorized'"]:
   with pytest.raises(psycopg.errors.InsufficientPrivilege):
    with psycopg.connect(url) as conn:conn.execute(query)
 with psycopg.connect(os.environ['DATABASE_URL']) as conn:
  assert conn.execute('SELECT * FROM webhook_deliveries').fetchall()==[]
  with pytest.raises(psycopg.errors.InsufficientPrivilege):conn.execute('SELECT * FROM webhook_receipts')

def test_fifth_crashed_attempt_becomes_dead_without_another_claim(delivery):
 w,_,tenant,admin=delivery;w.discover()
 for attempt in range(1,6):
  job=w.claim();assert job['attempts']==attempt
  with psycopg.connect(admin) as conn:conn.execute("UPDATE webhook_deliveries SET lease_until=now()-interval '1 second' WHERE tenant_id=%s",(tenant,))
 assert w.claim() is None
 with psycopg.connect(admin) as conn:assert conn.execute('SELECT status,attempts,last_result FROM webhook_deliveries WHERE tenant_id=%s',(tenant,)).fetchone()==('dead',5,'lease_expired')

def test_customer_delivery_metadata_is_tenant_scoped_and_read_only(delivery):
 w,_,tenant,_=delivery;w.discover();store=Store(os.environ['DATABASE_URL'])
 with store.tenant(tenant) as conn:assert len(conn.execute('SELECT event_id FROM webhook_deliveries').fetchall())==1
 with store.tenant('northstar') as conn:assert conn.execute('SELECT event_id FROM webhook_deliveries WHERE tenant_id=%s',(tenant,)).fetchall()==[]
 with pytest.raises(psycopg.errors.InsufficientPrivilege):
  with store.tenant(tenant) as conn:conn.execute("UPDATE webhook_deliveries SET status='delivered'")
