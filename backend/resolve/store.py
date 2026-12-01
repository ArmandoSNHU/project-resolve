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
            conn.execute("SELECT set_config('app.tenant_id', %s, true)", (tenant_id,))
            conn.execute("SET LOCAL statement_timeout = '5s'")
            yield conn

    def ping(self):
        try:
            with psycopg.connect(self.database_url, connect_timeout=3) as conn:
                conn.execute('SELECT 1 FROM tickets LIMIT 0')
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
            ticket = conn.execute('INSERT INTO tickets (tenant_id,title,description,severity) VALUES (%s,%s,%s,%s) RETURNING *',
                                  (tenant_id, data.title, data.description, data.severity)).fetchone()
            conn.execute('INSERT INTO audit_events (tenant_id,action,resource_id) VALUES (%s,%s,%s)', (tenant_id, 'ticket.created', ticket['id']))
            return ticket

    def update_ticket(self, tenant_id, ticket_id, status):
        with self.tenant(tenant_id) as conn:
            ticket = conn.execute('UPDATE tickets SET status=%s,updated_at=now() WHERE id=%s RETURNING *', (status, ticket_id)).fetchone()
            if ticket:
                conn.execute('INSERT INTO audit_events (tenant_id,action,resource_id) VALUES (%s,%s,%s)', (tenant_id, f'ticket.{status}', ticket_id))
            return ticket
