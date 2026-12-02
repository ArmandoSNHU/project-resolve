"""Bounded v1 webhook envelope and no-send capability plan; no network I/O."""
from datetime import datetime
import hashlib
import hmac
import json
import re
import time
from uuid import UUID

DESTINATION='http://webhook-receiver:8090/events'
MAX_BODY=4096
FIELDS={'event_id','event_type','tenant_id','ticket_id','severity','status','occurred_at'}
HEADER_NAMES=('x-resolve-event-id','x-resolve-timestamp','x-resolve-signature')

class InvalidWebhook(ValueError):
    def __init__(self):super().__init__('Invalid webhook envelope')

def validate_event(event):
    try:
        if not isinstance(event,dict) or set(event)!=FIELDS or not all(isinstance(v,str) for v in event.values()):raise InvalidWebhook()
        if event['event_type']!='ticket.created' or event['severity'] not in ('S1','S2','S3') or event['status']!='open':raise InvalidWebhook()
        if not re.fullmatch(r'[a-z][a-z0-9-]{1,47}',event['tenant_id']):raise InvalidWebhook()
        for field in ('event_id','ticket_id'):
            if str(UUID(event[field]))!=event[field]:raise InvalidWebhook()
        if not 20<=len(event['occurred_at'])<=40 or datetime.fromisoformat(event['occurred_at']).tzinfo is None:raise InvalidWebhook()
    except (ValueError,TypeError,OverflowError):raise InvalidWebhook() from None
    return event

def encode_event(event):
    validate_event(event)
    body=json.dumps(event,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
    if len(body)>MAX_BODY:raise InvalidWebhook()
    return body

def parse_event(body):
    if not isinstance(body,bytes) or not 1<=len(body)<=MAX_BODY:raise InvalidWebhook()
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise InvalidWebhook()
            result[key]=value
        return result
    try:event=json.loads(body,object_pairs_hook=pairs)
    except (ValueError,UnicodeError):raise InvalidWebhook() from None
    return validate_event(event)

def secret_valid(secret):
    if not isinstance(secret,bytes) or not 32<=len(secret)<=128:raise InvalidWebhook()

def envelope(timestamp,event_id,body):
    return b'resolve.v1\n'+timestamp.encode('ascii')+b'\n'+event_id.encode('ascii')+b'\n'+body

def sign(body,secret,*,now=None):
    event=parse_event(body);secret_valid(secret)
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 1000000000<=stamp<=9999999999:raise InvalidWebhook()
    timestamp=str(stamp)
    digest=hmac.new(secret,envelope(timestamp,event['event_id'],body),hashlib.sha256).hexdigest()
    return {'X-Resolve-Event-ID':event['event_id'],'X-Resolve-Timestamp':timestamp,'X-Resolve-Signature':'v1='+digest}

def verify(body,headers,secret,*,now=None):
    event=parse_event(body);secret_valid(secret)
    found={}
    for key,value in (headers.items() if hasattr(headers,'items') else headers):
        name=key.lower()
        if name not in HEADER_NAMES:continue
        if name in found or not isinstance(value,str):raise InvalidWebhook()
        found[name]=value
    if set(found)!=set(HEADER_NAMES):raise InvalidWebhook()
    timestamp=found['x-resolve-timestamp'];signature=found['x-resolve-signature']
    if not re.fullmatch(r'[1-9][0-9]{9}',timestamp) or not re.fullmatch(r'v1=[0-9a-f]{64}',signature):raise InvalidWebhook()
    current=int(time.time()) if now is None else now
    if type(current) is not int or abs(current-int(timestamp))>300 or found['x-resolve-event-id']!=event['event_id']:raise InvalidWebhook()
    expected=hmac.new(secret,envelope(timestamp,event['event_id'],body),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature[3:],expected):raise InvalidWebhook()
    return event

def delivery_plan(event,*,destination=DESTINATION):
    if destination!=DESTINATION:raise InvalidWebhook()
    body=encode_event(event)
    return {'dry_run':True,'network_send':False,'destination':DESTINATION,'event_id':event['event_id'],'tenant_id':event['tenant_id'],'body_bytes':len(body)}
