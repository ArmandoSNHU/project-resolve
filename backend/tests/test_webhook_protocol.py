import json
from uuid import uuid4
import pytest
from resolve.webhook_protocol import encode_event,sign,verify,delivery_plan,InvalidWebhook

SECRET=b'synthetic-test-signing-key-0000000000000000'

def event():
 return {'event_id':str(uuid4()),'event_type':'ticket.created','tenant_id':'northstar','ticket_id':str(uuid4()),'severity':'S3','status':'open','occurred_at':'2026-12-02T23:00:00+00:00'}

def test_signature_binds_exact_body_timestamp_and_event_id():
 body=encode_event(event());headers=sign(body,SECRET,now=1800000000)
 assert verify(body,headers,SECRET,now=1800000000)==json.loads(body)
 for changed in [body.replace(b'S3',b'S1'),body+b' ']:
  with pytest.raises(InvalidWebhook):verify(changed,headers,SECRET,now=1800000000)
 for name,value in [('X-Resolve-Event-ID',str(uuid4())),('X-Resolve-Timestamp','1800000001'),('X-Resolve-Signature','v1='+'0'*64)]:
  with pytest.raises(InvalidWebhook):verify(body,{**headers,name:value},SECRET,now=1800000000)

@pytest.mark.parametrize('delta',[-301,301])
def test_stale_and_future_envelopes_rejected(delta):
 body=encode_event(event());h=sign(body,SECRET,now=1800000000)
 with pytest.raises(InvalidWebhook):verify(body,h,SECRET,now=1800000000+delta)

def test_wrong_secret_and_duplicate_or_missing_headers_rejected():
 body=encode_event(event());h=sign(body,SECRET,now=1800000000)
 with pytest.raises(InvalidWebhook):verify(body,h,b'another-test-key-00000000000000000',now=1800000000)
 with pytest.raises(InvalidWebhook):verify(body,[*h.items(),('x-resolve-signature',h['X-Resolve-Signature'])],SECRET,now=1800000000)
 with pytest.raises(InvalidWebhook):verify(body,{},SECRET,now=1800000000)

@pytest.mark.parametrize('change',[{'description':'forbidden free text'},{'event_type':'unknown'},{'tenant_id':'../other'},{'severity':'S4'},{'status':'closed'},{'event_id':'not-uuid'},{'occurred_at':'yesterday'},{'ticket_id':None}])
def test_payload_contract_rejects_invalid_or_unexpected_fields(change):
 with pytest.raises(InvalidWebhook):encode_event({**event(),**change})

def test_noncanonical_duplicate_and_oversized_json_rejected():
 body=encode_event(event());h=sign(body,SECRET,now=1800000000)
 for bad in [b'x'*4097,b'{"event_id":"a","event_id":"b"}',body.replace(b'"S3"',b'null')]:
  with pytest.raises(InvalidWebhook):verify(bad,h,SECRET,now=1800000000)

def test_delivery_plan_is_no_send_and_never_contains_secret():
 payload=event();plan=delivery_plan(payload)
 assert plan['dry_run'] is True and plan['network_send'] is False
 assert plan['destination']=='http://webhook-receiver:8090/events'
 assert plan['event_id']==payload['event_id'] and plan['body_bytes']<=4096
 assert 'signature' not in str(plan).lower() and SECRET.decode() not in str(plan)

@pytest.mark.parametrize('target',['https://example.com','http://localhost:8090/events','http://webhook-receiver:8090/events?x=1','http://user:pass@webhook-receiver:8090/events','http://webhook-receiver:8090/other'])
def test_arbitrary_targets_are_refused_even_in_dry_run(target):
 with pytest.raises(InvalidWebhook):delivery_plan(event(),destination=target)
