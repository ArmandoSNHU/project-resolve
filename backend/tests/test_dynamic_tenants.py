import os
from uuid import uuid4
import psycopg
import pytest
from test_authorization import auth,headers


def test_third_tenant_writes_and_isolation(auth):
    c,grant,subject,settings=auth
    tenant='test-'+uuid4().hex
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        assert conn.execute('SELECT current_database()').fetchone()[0]=='resolve_test'
        conn.execute("INSERT INTO organizations(tenant_id,display_name) VALUES (%s,'Synthetic third tenant')",(tenant,))
    try:
        grant(tenant,'customer_admin')
        response=c.post('/api/v1/tickets',headers=headers(tenant),json={'title':'Third tenant acceptance'})
        assert response.status_code==201
        assert response.json()['tenant_id']==tenant
        assert c.get('/api/v1/organization',headers=headers(tenant)).json()['tenant_id']==tenant
        assert c.get('/api/v1/organization',headers=headers('northstar')).status_code==403
        assert c.get('/api/v1/onboarding',headers=headers(tenant)).status_code==200
        with psycopg.connect(settings.database_url) as conn:
            conn.execute("SELECT set_config('app.tenant_id','northstar',true)")
            assert conn.execute('SELECT count(*) FROM tickets WHERE tenant_id=%s',(tenant,)).fetchone()[0]==0
    finally:
        with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
            conn.execute('DELETE FROM audit_events WHERE tenant_id=%s',(tenant,))
            conn.execute('DELETE FROM ticket_idempotency WHERE tenant_id=%s',(tenant,))
            conn.execute('DELETE FROM outbox_events WHERE tenant_id=%s',(tenant,))
            conn.execute('DELETE FROM tickets WHERE tenant_id=%s',(tenant,))
            conn.execute('DELETE FROM memberships WHERE tenant_id=%s',(tenant,))
            conn.execute('DELETE FROM onboarding_state WHERE tenant_id=%s',(tenant,))
            conn.execute('DELETE FROM organizations WHERE tenant_id=%s',(tenant,))


def test_unknown_ticket_tenant_rejected_by_foreign_key():
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
            conn.execute("INSERT INTO tickets(tenant_id,title,severity) VALUES (%s,'Unknown tenant','S3')",('missing-'+uuid4().hex,))


@pytest.mark.parametrize('tenant',['Uppercase','space invalid','../path','x'*49])
def test_invalid_organization_slug_rejected(tenant):
    with pytest.raises(psycopg.errors.CheckViolation):
        with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
            conn.execute("INSERT INTO organizations(tenant_id,display_name) VALUES (%s,'Invalid synthetic tenant')",(tenant,))


def test_runtime_cannot_create_organization(auth):
    _,_,_,settings=auth
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with psycopg.connect(settings.database_url) as conn:
            conn.execute("SELECT set_config('app.tenant_id','new-synthetic',true)")
            conn.execute("INSERT INTO organizations(tenant_id,display_name) VALUES ('new-synthetic','Unauthorized')")
