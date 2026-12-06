from contextlib import contextmanager
from .observability import Observability
import hashlib
import hmac
import secrets
import json
import re
from uuid import uuid4
from fastapi.encoders import jsonable_encoder
from psycopg.types.json import Jsonb

import psycopg
from psycopg.rows import dict_row


class IdempotencyConflict(Exception):pass
class KeyLimit(Exception):pass

class Store:
    KEY_FIELDS='id,tenant_id,name,scopes,created_at,expires_at,revoked_at'

    def integration_status(self,access):
        with self.tenant(access) as conn:
            subscription=conn.execute('SELECT enabled FROM webhook_subscriptions').fetchone()
            counts={state:0 for state in ('pending','inflight','delivered','dead')}
            counts.update({row['status']:row['n'] for row in conn.execute('SELECT status,count(*) AS n FROM webhook_deliveries GROUP BY status').fetchall()})
            rows=conn.execute('SELECT event_id,status,attempts,last_result,updated_at FROM webhook_deliveries ORDER BY updated_at DESC,event_id LIMIT 50').fetchall()
            return {'enabled':bool(subscription and subscription['enabled']),'counts':counts,'deliveries':rows,'checked_at':conn.execute('SELECT now() AS at').fetchone()['at']}

    def list_keys(self, access):
        with self.tenant(access) as conn:
            return conn.execute(f'SELECT {self.KEY_FIELDS} FROM integration_keys ORDER BY created_at DESC,id LIMIT 100').fetchall()

    def create_key(self, access, data):
        key_id=uuid4()
        token=f'rslv_{key_id.hex}.{secrets.token_urlsafe(32)}'
        digest=hashlib.sha256(token.encode()).hexdigest()
        with self.tenant(access) as conn:
            conn.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',('integration-keys:'+str(access),))
            count=conn.execute('SELECT count(*) AS n FROM integration_keys WHERE revoked_at IS NULL AND expires_at>now()').fetchone()['n']
            if count>=20:raise KeyLimit()
            row=conn.execute(f'INSERT INTO integration_keys(id,tenant_id,name,secret_hash,scopes,expires_at,created_by_issuer,created_by_subject) VALUES (%s,%s,%s,%s,%s,now()+%s*interval \'1 second\',%s,%s) RETURNING {self.KEY_FIELDS}',
                (key_id,str(access),data.name,digest,data.scopes,data.ttl_seconds,access.issuer,access.subject)).fetchone()
            conn.execute('INSERT INTO audit_events(tenant_id,action,resource_id) VALUES (%s,%s,%s)',(str(access),'api_key.created',key_id))
            return {**row,'key':token}

    def revoke_key(self, access, key_id):
        with self.tenant(access) as conn:
            row=conn.execute('UPDATE integration_keys SET revoked_at=now() WHERE id=%s AND revoked_at IS NULL RETURNING id',(key_id,)).fetchone()
            if row:conn.execute('INSERT INTO audit_events(tenant_id,action,resource_id) VALUES (%s,%s,%s)',(str(access),'api_key.revoked',key_id))

    def authenticate_key(self, token):
        from uuid import UUID
        match=re.fullmatch(r'rslv_([0-9a-f]{32})\.[A-Za-z0-9_-]{43}',token)
        if not match:return None
        with self.connection(self.database_url,connect_timeout=3,row_factory=dict_row) as conn:
            conn.execute("SELECT set_config('app.integration_key_id',%s,true)",(str(UUID(hex=match[1])),))
            conn.execute("SET LOCAL statement_timeout = '5s'")
            row=conn.execute('SELECT id,tenant_id,scopes,secret_hash FROM integration_keys WHERE id=%s AND revoked_at IS NULL AND expires_at>now()',(UUID(hex=match[1]),)).fetchone()
            if not row or not hmac.compare_digest(row.pop('secret_hash'),hashlib.sha256(token.encode()).hexdigest()):return None
            return row

    def __init__(self, database_url, *, observability=None):
        self.database_url = database_url
        self.observability=observability or Observability('resolve-api')

    @contextmanager
    def connection(self,*args,**kwargs):
        with self.observability.span('db.transaction'):
            with psycopg.connect(*args,**kwargs) as conn:yield conn

    @contextmanager
    def tenant(self, tenant_id):
        # Transaction-local context and fresh connections avoid leaked tenant state.
        with self.connection(self.database_url, connect_timeout=3, row_factory=dict_row) as conn:
            conn.execute("SELECT set_config('app.tenant_id', %s, true)", (str(tenant_id),))
            conn.execute("SET LOCAL statement_timeout = '5s'")
            for field in ('issuer','subject','role'):
                conn.execute("SELECT set_config(%s,%s,true)", ('app.actor_'+field,getattr(tenant_id,field,'legacy-bootstrap' if field!='role' else 'bootstrap')))
            yield conn

    def memberships(self, issuer, subject):
        with self.connection(self.database_url,connect_timeout=3,row_factory=dict_row) as conn:
            conn.execute("SELECT set_config('app.issuer',%s,true),set_config('app.subject',%s,true)",(issuer,subject))
            return conn.execute('SELECT tenant_id,role FROM memberships WHERE active ORDER BY tenant_id').fetchall()

    def audit_support(self, tenant_id, request_id, action, reason):
        with self.tenant(tenant_id) as conn:
            conn.execute('INSERT INTO support_access_events (tenant_id,actor_issuer,actor_subject,request_id,action,reason) VALUES (%s,%s,%s,%s,%s,%s)',(str(tenant_id),tenant_id.issuer,tenant_id.subject,request_id,action,reason))

    def ping(self):
        try:
            with self.connection(self.database_url, connect_timeout=3) as conn:
                conn.execute('SELECT 1 FROM tickets LIMIT 0')
                conn.execute('SELECT 1 FROM organizations LIMIT 0')
            return True
        except psycopg.Error:
            return False

    def list_tickets(self, tenant_id):
        with self.tenant(tenant_id) as conn:
            return conn.execute('SELECT * FROM tickets ORDER BY created_at DESC, id DESC LIMIT 200').fetchall()

    def get_ticket(self, tenant_id, ticket_id):
        with self.tenant(tenant_id) as conn:
            return conn.execute('SELECT * FROM tickets WHERE id=%s', (ticket_id,)).fetchone()

    def create_ticket(self, tenant_id, data, idempotency_key=None):
        scope=None
        if idempotency_key is not None:
            if not isinstance(idempotency_key,str) or not re.fullmatch(r'[A-Za-z0-9._:-]{1,128}',idempotency_key):raise ValueError('Invalid idempotency key')
            scope=(str(tenant_id),getattr(tenant_id,'issuer','legacy-bootstrap'),getattr(tenant_id,'subject','legacy-bootstrap'),hashlib.sha256(idempotency_key.encode()).hexdigest())
            request_hash=hashlib.sha256(json.dumps(data.model_dump(mode='json'),sort_keys=True,separators=(',',':')).encode()).hexdigest()
        with self.tenant(tenant_id) as conn:
            if scope:
                conn.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',(json.dumps(scope),))
                previous=conn.execute('SELECT request_hash,response FROM ticket_idempotency WHERE tenant_id=%s AND actor_issuer=%s AND actor_subject=%s AND key_hash=%s',scope).fetchone()
                if previous:
                    if previous['request_hash']!=request_hash:raise IdempotencyConflict()
                    return previous['response']
            severity = data.severity
            if severity is None:
                severity = conn.execute('SELECT default_severity FROM organizations').fetchone()['default_severity']
            ticket = conn.execute('INSERT INTO tickets (tenant_id,title,description,severity) VALUES (%s,%s,%s,%s) RETURNING *',
                                  (tenant_id, data.title, data.description, severity)).fetchone()
            conn.execute('INSERT INTO audit_events (tenant_id,action,resource_id) VALUES (%s,%s,%s)', (tenant_id, 'ticket.created', ticket['id']))
            self.enqueue_ticket(conn,ticket)
            if scope:
                conn.execute('INSERT INTO ticket_idempotency(tenant_id,actor_issuer,actor_subject,key_hash,request_hash,ticket_id,response) VALUES (%s,%s,%s,%s,%s,%s,%s)',(*scope,request_hash,ticket['id'],Jsonb(jsonable_encoder(ticket))))
            return ticket

    @staticmethod
    def enqueue_ticket(conn,ticket):
        event_id=uuid4()
        payload={'event_id':str(event_id),'event_type':'ticket.created','tenant_id':ticket['tenant_id'],'ticket_id':str(ticket['id']),
                 'severity':ticket['severity'],'status':ticket['status'],'occurred_at':ticket['created_at'].isoformat()}
        conn.execute('INSERT INTO outbox_events(id,tenant_id,ticket_id,event_type,payload) VALUES (%s,%s,%s,%s,%s)',
                     (event_id,ticket['tenant_id'],ticket['id'],'ticket.created',Jsonb(payload)))

    def get_organization(self, tenant_id):
        with self.tenant(tenant_id) as conn:
            return conn.execute('SELECT * FROM organizations').fetchone()

    def update_organization(self, tenant_id, data):
        with self.tenant(tenant_id) as conn:
            profile = conn.execute('UPDATE organizations SET display_name=%s,timezone=%s,default_severity=%s,version=version+1,updated_at=now() WHERE version=%s RETURNING *',
                                   (data.display_name, data.timezone, data.default_severity, data.version)).fetchone()
            if profile:
                conn.execute('INSERT INTO audit_events (tenant_id,action,resource_id) VALUES (%s,%s,%s)', (tenant_id, 'organization.updated', profile['id']))
            return profile

    def update_ticket(self, tenant_id, ticket_id, status):
        with self.tenant(tenant_id) as conn:
            ticket = conn.execute('UPDATE tickets SET status=%s,updated_at=now() WHERE id=%s RETURNING *', (status, ticket_id)).fetchone()
            if ticket:
                conn.execute('INSERT INTO audit_events (tenant_id,action,resource_id) VALUES (%s,%s,%s)', (tenant_id, f'ticket.{status}', ticket_id))
            return ticket

    @staticmethod
    def onboarding_snapshot(conn):
        row=conn.execute('SELECT o.*,s.confirmed_version,s.accepted_version,s.accepted AS stored_accepted,s.checks,s.checked_at FROM organizations o LEFT JOIN onboarding_state s USING(tenant_id)').fetchone()
        if not row:return None
        state={key:row.pop(key) for key in ('confirmed_version','accepted_version','stored_accepted','checks','checked_at')}
        state['accepted']=bool(state.pop('stored_accepted') and state['accepted_version']==row['version'])
        state['organization']=row
        return state

    def onboarding(self,tenant_id):
        with self.tenant(tenant_id) as conn:return self.onboarding_snapshot(conn)

    def confirm_onboarding(self,tenant_id,data):
        with self.tenant(tenant_id) as conn:
            profile=conn.execute('UPDATE organizations SET display_name=%s,timezone=%s,default_severity=%s,version=version+1,updated_at=now() WHERE version=%s RETURNING *',
                (data.display_name,data.timezone,data.default_severity,data.version)).fetchone()
            if not profile:return None
            conn.execute('INSERT INTO onboarding_state (tenant_id,confirmed_version) VALUES (%s,%s) ON CONFLICT (tenant_id) DO UPDATE SET confirmed_version=excluded.confirmed_version,accepted=false,accepted_version=NULL,checks=NULL,checked_at=NULL,updated_at=now()', (str(tenant_id),profile['version']))
            conn.execute('INSERT INTO audit_events (tenant_id,action,resource_id) VALUES (%s,%s,%s)',(str(tenant_id),'onboarding.profile_confirmed',profile['id']))
            return self.onboarding_snapshot(conn)

    def accept_onboarding(self,tenant_id,version,checks):
        from psycopg.types.json import Jsonb
        with self.tenant(tenant_id) as conn:
            profile=conn.execute('SELECT id,version FROM organizations FOR UPDATE').fetchone()
            state=conn.execute('SELECT confirmed_version FROM onboarding_state FOR UPDATE').fetchone()
            if not profile or not state or profile['version']!=version or state['confirmed_version']!=version:return None
            passed=all(checks.values())
            conn.execute('UPDATE onboarding_state SET accepted=%s,accepted_version=%s,checks=%s,checked_at=clock_timestamp(),updated_at=now()', (passed,version,Jsonb(checks)))
            conn.execute('INSERT INTO audit_events (tenant_id,action,resource_id) VALUES (%s,%s,%s)',(str(tenant_id),'onboarding.accepted' if passed else 'onboarding.failed',profile['id']))
            return self.onboarding_snapshot(conn)
