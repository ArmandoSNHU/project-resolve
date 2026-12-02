import hashlib
from unittest.mock import Mock,patch
from fastapi.testclient import TestClient
import pytest
from resolve.receiver import create_receiver
from resolve.webhook_transport import send,run_once
from resolve.webhook_protocol import encode_event,sign
from test_delivery_store import delivery

SECRET=b'synthetic-runtime-signing-key-0000000000'

def test_receiver_authenticates_and_persists_duplicate_once(delivery):
 w,r,tenant,_=delivery;w.discover();event=w.claim()['payload'];body=encode_event(event);h={**sign(body,SECRET),'Content-Type':'application/json'}
 with TestClient(create_receiver(store=r,keys={tenant:SECRET})) as client:
  assert client.post('/events',content=body,headers=h).status_code==201
  assert client.post('/events',content=body,headers=h).status_code==200
  changed=encode_event({**event,'severity':'S1'})
  assert client.post('/events',content=changed,headers={**sign(changed,SECRET),'Content-Type':'application/json'}).status_code==409
  assert client.post('/events',content=body,headers={**h,'X-Resolve-Signature':'v1='+'0'*64}).status_code==401
  assert client.post('/events',content=body,headers=[*h.items(),('x-resolve-signature',h['X-Resolve-Signature'])]).status_code==401
  assert client.post('/events',content=b'x'*4097,headers={'Content-Type':'application/json'}).status_code==413
  assert client.post('/events',content=body,headers={**h,'Content-Type':'text/plain'}).status_code==415

def test_receiver_rejects_unregistered_tenant_without_database_call(delivery):
 w,_,_,_=delivery;w.discover();body=encode_event(w.claim()['payload']);store=Mock()
 with TestClient(create_receiver(store=store,keys={})) as client:
  assert client.post('/events',content=body,headers={**sign(body,SECRET),'Content-Type':'application/json'}).status_code==401
 store.accept.assert_not_called()

def test_default_transport_and_worker_perform_no_network_or_database_calls(delivery):
 w,_,_,_=delivery;w.discover();event=w.claim()['payload'];store=Mock()
 with patch('http.client.HTTPConnection',side_effect=AssertionError('network forbidden')):
  assert send(event,SECRET)['network_send'] is False
  assert run_once(store,{})['dry_run'] is True
 assert store.mock_calls==[]

@pytest.mark.parametrize('status,success,result',[(201,True,'accepted'),(200,True,'accepted'),(302,False,'http_302'),(503,False,'http_503')])
def test_transport_uses_fixed_target_no_redirects_and_no_remote_body(status,success,result,delivery):
 w,_,_,_=delivery;w.discover();event=w.claim()['payload']
 connection=Mock();response=Mock(status=status);connection.getresponse.return_value=response
 with patch('http.client.HTTPConnection',return_value=connection) as ctor:
  assert send(event,SECRET,run=True)=={'success':success,'result':result}
  ctor.assert_called_once_with('webhook-receiver',8090,timeout=5)
 assert connection.request.call_args.args[:2]==('POST','/events')
 response.read.assert_not_called();connection.close.assert_called_once()

def test_transport_timeout_is_sanitized(delivery):
 w,_,_,_=delivery;w.discover();event=w.claim()['payload'];connection=Mock();connection.request.side_effect=TimeoutError('private fixture error')
 with patch('http.client.HTTPConnection',return_value=connection):assert send(event,SECRET,run=True)=={'success':False,'result':'timeout'}

def test_worker_checks_signing_capability_before_claiming_or_sending():
 store=Mock();store.enabled_tenants.return_value=['northstar']
 with pytest.raises(ValueError):run_once(store,{},run=True)
 store.claim.assert_not_called();store.discover.assert_not_called()

def test_worker_runs_only_one_claim_and_records_sanitized_outcome(delivery):
 w,_,tenant,_=delivery
 with patch('resolve.webhook_transport.send',return_value={'success':False,'result':'http_503'}) as transport:
  result=run_once(w,{tenant:SECRET},run=True)
  assert result['attempted'] is True and result['result']=='http_503'
  transport.assert_called_once()
