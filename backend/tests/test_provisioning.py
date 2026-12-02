import os
from uuid import uuid4
import psycopg
import pytest
from resolve.provisioning import provision,change_membership,validate_request,ISSUER


@pytest.fixture
def request_data():
    value={'tenant_id':'test-'+uuid4().hex,'display_name':'Synthetic operator customer','timezone':'UTC','default_severity':'S3'}
    yield value
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        assert conn.execute('SELECT current_database()').fetchone()[0]=='resolve_test'
        for table in ('audit_events','operator_provisioning','memberships','organizations'):
            conn.execute(psycopg.sql.SQL('DELETE FROM {} WHERE tenant_id=%s').format(psycopg.sql.Identifier(table)),(value['tenant_id'],))


def test_provision_retry_preserves_customer_edits_and_audits_once(request_data):
    subject='test-'+uuid4().hex
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        first=provision(conn,request_data,subject)
        conn.execute("UPDATE organizations SET display_name='Customer edited profile' WHERE tenant_id=%s",(request_data['tenant_id'],))
        second=provision(conn,request_data,subject)
        assert first['created'] and not second['created']
        assert conn.execute('SELECT display_name FROM organizations WHERE tenant_id=%s',(request_data['tenant_id'],)).fetchone()[0]=='Customer edited profile'
        assert conn.execute('SELECT count(*) FROM audit_events WHERE tenant_id=%s',(request_data['tenant_id'],)).fetchone()[0]==2
        with pytest.raises(ValueError):provision(conn,{**request_data,'timezone':'Europe/London'},subject)
        with pytest.raises(ValueError):provision(conn,request_data,'another-subject')


def test_membership_recovery_is_audited_and_provision_does_not_reactivate(request_data):
    subject='test-'+uuid4().hex
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        provision(conn,request_data,subject)
        assert change_membership(conn,request_data['tenant_id'],subject,False)['changed']
        assert not change_membership(conn,request_data['tenant_id'],subject,False)['changed']
        with pytest.raises(ValueError):provision(conn,request_data,subject)
        assert change_membership(conn,request_data['tenant_id'],subject,True)['changed']
        assert conn.execute('SELECT count(*) FROM audit_events WHERE tenant_id=%s',(request_data['tenant_id'],)).fetchone()[0]==4


def test_unmanaged_organization_is_not_adopted(request_data):
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        conn.execute('INSERT INTO organizations(tenant_id,display_name) VALUES (%s,%s)',(request_data['tenant_id'],request_data['display_name']))
        with pytest.raises(ValueError):provision(conn,request_data,'unmanaged-test')
        assert conn.execute('SELECT count(*) FROM memberships WHERE tenant_id=%s',(request_data['tenant_id'],)).fetchone()[0]==0


def test_provision_audit_failure_rolls_back(request_data):
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        assert conn.execute('SELECT current_database()').fetchone()[0]=='resolve_test'
        conn.execute("CREATE OR REPLACE FUNCTION reject_operator_test_audit() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.action LIKE 'operator.%' THEN RAISE EXCEPTION 'synthetic audit failure'; END IF; RETURN NEW; END $$")
        conn.execute('CREATE TRIGGER reject_operator_test_audit BEFORE INSERT ON audit_events FOR EACH ROW EXECUTE FUNCTION reject_operator_test_audit()')
        try:
            with pytest.raises(psycopg.Error):provision(conn,request_data,'audit-failure-test')
            assert conn.execute('SELECT count(*) FROM organizations WHERE tenant_id=%s',(request_data['tenant_id'],)).fetchone()[0]==0
        finally:
            conn.execute('DROP TRIGGER reject_operator_test_audit ON audit_events')
            conn.execute('DROP FUNCTION reject_operator_test_audit()')


@pytest.mark.parametrize('changes',[{'tenant_id':'northstar'},{'tenant_id':'../escape'},{'timezone':'wrong'},{'default_severity':'S0'},{'display_name':' '},{'extra':'field'}])
def test_request_rejects_invalid_fields(changes):
    with pytest.raises(ValueError):validate_request({'tenant_id':'synthetic-new','display_name':'Synthetic new','timezone':'UTC','default_severity':'S3',**changes})


def test_runtime_cannot_read_operator_provisioning_records():
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with psycopg.connect(os.environ['DATABASE_URL']) as conn:
            conn.execute('SELECT * FROM operator_provisioning')
