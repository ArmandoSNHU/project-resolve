from unittest.mock import Mock,patch
import pytest
from resolve import webhook_service,webhook_operator
from test_delivery_store import delivery
import psycopg

def test_operator_controls_are_dry_by_default_and_audit_only_changes(delivery):
 _,_,tenant,admin_url=delivery
 assert webhook_operator.control(admin_url,'disable',tenant)['dry_run'] is True
 with psycopg.connect(admin_url) as conn:assert conn.execute('SELECT enabled FROM webhook_subscriptions WHERE tenant_id=%s',(tenant,)).fetchone()[0] is True
 disabled=webhook_operator.control(admin_url,'disable',tenant,run=True)
 assert disabled['changed'] is True and disabled['enabled'] is False
 assert webhook_operator.control(admin_url,'disable',tenant,run=True)['changed'] is False
 enabled=webhook_operator.control(admin_url,'enable',tenant,run=True)
 assert enabled['changed'] is True and enabled['enabled'] is True
 with psycopg.connect(admin_url) as conn:
  assert conn.execute('SELECT count(*) FROM audit_events WHERE tenant_id=%s AND action LIKE %s',(tenant,'webhook.%')).fetchone()[0]==2

def test_operator_retry_preserves_event_id_and_requires_dead_state(delivery):
 w,_,tenant,admin_url=delivery;w.discover();job=w.claim()
 assert webhook_operator.control(admin_url,'retry',tenant,str(job['event_id']),run=True)['changed'] is False
 with psycopg.connect(admin_url) as conn:conn.execute("UPDATE webhook_deliveries SET status='dead',attempts=5,lease_token=NULL,lease_until=NULL WHERE tenant_id=%s",(tenant,))
 assert webhook_operator.control(admin_url,'retry',tenant,str(job['event_id']))['eligible'] is True
 assert w.claim() is None
 assert webhook_operator.control(admin_url,'retry',tenant,str(job['event_id']),run=True)['changed'] is True
 retry=w.claim();assert retry['event_id']==job['event_id'] and retry['attempts']==1

def test_worker_cli_is_dry_run_without_reading_configuration(capsys):
 with patch.object(webhook_service,'load_config',side_effect=AssertionError('secret read')):
  assert webhook_service.main([])==0
 assert '"network_send": false' in capsys.readouterr().out

def test_worker_explicit_once_records_only_aggregate_result(capsys):
 with patch.object(webhook_service,'load_config',return_value=('private-db-url',{})),patch.object(webhook_service,'DeliveryStore'),patch.object(webhook_service,'run_once',return_value={'attempted':False}) as tick:
  assert webhook_service.main(['--run','--once'])==0
  tick.assert_called_once();assert tick.call_args.kwargs=={'run':True}
 assert 'private-db-url' not in capsys.readouterr().out

def test_operator_never_overwrites_existing_unmatched_role_password():
 admin=Mock();admin.__enter__=Mock(return_value=admin);admin.__exit__=Mock(return_value=False)
 admin.execute.return_value.fetchone.side_effect=[(False,False,False,False,False,True),(0,)]
 def connect(url,**kwargs):
  if url=='admin':return admin
  raise webhook_operator.psycopg.OperationalError('synthetic login refusal')
 with patch.object(webhook_operator.psycopg,'connect',side_effect=connect):
  with pytest.raises(webhook_operator.psycopg.OperationalError):webhook_operator.ensure_roles('admin',{'worker':('existing-worker-config',{}),'receiver':('existing-receiver-config',{})})
 assert all('ALTER ROLE' not in str(call) for call in admin.execute.call_args_list)
