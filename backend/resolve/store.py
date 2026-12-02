from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row


class Store:
    def __init__(self, database_url):
        self.database_url = database_url

    @contextmanager
    def tenant(self, tenant_id):
        # Transaction-local context and fresh connections avoid leaked tenant state.
        with psycopg.connect(self.database_url, connect_timeout=3, row_factory=dict_row) as conn:
            conn.execute("SELECT set_config('app.tenant_id', %s, true)", (str(tenant_id),))
            conn.execute("SET LOCAL statement_timeout = '5s'")
            for field in ('issuer','subject','role'):
                conn.execute("SELECT set_config(%s,%s,true)", ('app.actor_'+field,getattr(tenant_id,field,'legacy-bootstrap' if field!='role' else 'bootstrap')))
            yield conn

    def memberships(self, issuer, subject):
        with psycopg.connect(self.database_url,connect_timeout=3,row_factory=dict_row) as conn:
            conn.execute("SELECT set_config('app.issuer',%s,true),set_config('app.subject',%s,true)",(issuer,subject))
            return conn.execute('SELECT tenant_id,role FROM memberships WHERE active ORDER BY tenant_id').fetchall()

    def audit_support(self, tenant_id, request_id, action, reason):
        with self.tenant(tenant_id) as conn:
            conn.execute('INSERT INTO support_access_events (tenant_id,actor_issuer,actor_subject,request_id,action,reason) VALUES (%s,%s,%s,%s,%s,%s)',(str(tenant_id),tenant_id.issuer,tenant_id.subject,request_id,action,reason))

    def ping(self):
        try:
            with psycopg.connect(self.database_url, connect_timeout=3) as conn:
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

    def create_ticket(self, tenant_id, data):
        with self.tenant(tenant_id) as conn:
            severity = data.severity
            if severity is None:
                severity = conn.execute('SELECT default_severity FROM organizations').fetchone()['default_severity']
            ticket = conn.execute('INSERT INTO tickets (tenant_id,title,description,severity) VALUES (%s,%s,%s,%s) RETURNING *',
                                  (tenant_id, data.title, data.description, severity)).fetchone()
            conn.execute('INSERT INTO audit_events (tenant_id,action,resource_id) VALUES (%s,%s,%s)', (tenant_id, 'ticket.created', ticket['id']))
            return ticket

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
