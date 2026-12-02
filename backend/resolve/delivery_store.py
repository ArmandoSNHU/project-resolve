"""Durable delivery leases and deduplicated receiver inbox; no network I/O."""
from contextlib import contextmanager
import re
from uuid import uuid4
import psycopg
from psycopg.rows import dict_row
from .webhook_protocol import validate_event

class ReceiptConflict(Exception):pass

class DeliveryStore:
    def __init__(self,database_url):self.database_url=database_url

    @contextmanager
    def connection(self):
        with psycopg.connect(self.database_url,connect_timeout=3,row_factory=dict_row) as conn:
            conn.execute("SET LOCAL statement_timeout='5s'")
            yield conn

    def discover(self):
        with self.connection() as conn:
            rows=conn.execute('''INSERT INTO webhook_deliveries(event_id,tenant_id)
              SELECT e.id,e.tenant_id FROM outbox_events e JOIN webhook_subscriptions s USING(tenant_id)
              WHERE s.enabled AND NOT EXISTS(SELECT 1 FROM webhook_deliveries d WHERE d.event_id=e.id)
              ORDER BY e.created_at,e.id LIMIT 100 ON CONFLICT DO NOTHING RETURNING event_id''').fetchall()
            return len(rows)

    def enabled_tenants(self):
        with self.connection() as conn:
            return [row['tenant_id'] for row in conn.execute('SELECT tenant_id FROM webhook_subscriptions WHERE enabled ORDER BY tenant_id').fetchall()]

    def claim(self):
        with self.connection() as conn:
            conn.execute("""UPDATE webhook_deliveries SET status='dead',lease_token=NULL,lease_until=NULL,last_result='lease_expired',updated_at=now()
              WHERE status='inflight' AND lease_until<=now() AND attempts>=5""")
            row=conn.execute("""SELECT d.event_id FROM webhook_deliveries d JOIN webhook_subscriptions s USING(tenant_id)
              WHERE s.enabled AND d.attempts<5 AND ((d.status='pending' AND d.next_attempt_at<=now()) OR (d.status='inflight' AND d.lease_until<=now()))
              ORDER BY d.next_attempt_at,d.event_id LIMIT 1 FOR UPDATE OF d SKIP LOCKED""").fetchone()
            if not row:return None
            job=conn.execute("""UPDATE webhook_deliveries SET status='inflight',attempts=attempts+1,lease_token=%s,
              lease_until=now()+interval '30 seconds',updated_at=now() WHERE event_id=%s RETURNING *""",(uuid4(),row['event_id'])).fetchone()
            job['payload']=conn.execute('SELECT payload FROM outbox_events WHERE id=%s',(row['event_id'],)).fetchone()['payload']
            return job

    def finish(self,event_id,lease_token,success,result):
        if type(success) is not bool or not isinstance(result,str) or not re.fullmatch(r'accepted|timeout|network_error|http_[1-5][0-9]{2}',result):raise ValueError('Invalid delivery result')
        if success!=(result=='accepted'):raise ValueError('Inconsistent delivery result')
        with self.connection() as conn:
            row=conn.execute("""UPDATE webhook_deliveries SET status=CASE WHEN %s THEN 'delivered' WHEN attempts>=5 THEN 'dead' ELSE 'pending' END,
              next_attempt_at=now()+power(2,attempts)*interval '1 second',lease_token=NULL,lease_until=NULL,last_result=%s,updated_at=now()
              WHERE event_id=%s AND lease_token=%s AND status='inflight' AND lease_until>now() RETURNING event_id""",(success,result,event_id,lease_token)).fetchone()
            return row is not None

class ReceiptStore(DeliveryStore):
    def accept(self,event,body_hash):
        validate_event(event)
        if not isinstance(body_hash,str) or not re.fullmatch(r'[0-9a-f]{64}',body_hash):raise ValueError('Invalid body digest')
        with self.connection() as conn:
            row=conn.execute('INSERT INTO webhook_receipts(event_id,tenant_id,body_hash) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING RETURNING event_id',
                (event['event_id'],event['tenant_id'],body_hash)).fetchone()
            if row:return 'accepted'
            previous=conn.execute('SELECT tenant_id,body_hash FROM webhook_receipts WHERE event_id=%s',(event['event_id'],)).fetchone()
            if previous['tenant_id']!=event['tenant_id'] or previous['body_hash']!=body_hash:raise ReceiptConflict()
            return 'duplicate'
