"""Explicit opt-in transport to the single private receiver; redirects never followed."""
import http.client
from .webhook_protocol import delivery_plan,encode_event,sign,secret_valid

def send(event,secret,*,run=False):
    plan=delivery_plan(event)
    if not run:return plan
    body=encode_event(event);headers={**sign(body,secret),'Content-Type':'application/json'}
    connection=http.client.HTTPConnection('webhook-receiver',8090,timeout=5)
    try:
        connection.request('POST','/events',body=body,headers=headers)
        response=connection.getresponse()
        status=response.status
        response.close()
        if status in (200,201):return {'success':True,'result':'accepted'}
        return {'success':False,'result':'http_'+str(status) if 100<=status<=599 else 'network_error'}
    except TimeoutError:return {'success':False,'result':'timeout'}
    except (OSError,http.client.HTTPException):return {'success':False,'result':'network_error'}
    finally:connection.close()

def run_once(store,keys,*,run=False):
    if not run:return {'dry_run':True,'network_send':False,'database_mutations':False,'destination':'http://webhook-receiver:8090/events'}
    enabled=store.enabled_tenants()
    if any(tenant not in keys for tenant in enabled):raise ValueError('Enabled tenant lacks signing configuration')
    for tenant in enabled:secret_valid(keys[tenant])
    discovered=store.discover();job=store.claim()
    if not job:return {'attempted':False,'discovered':discovered}
    # Recheck local capability after the claim: subscription changes can race a poll.
    secret=keys.get(job['tenant_id'])
    if secret is None:raise ValueError('Claimed tenant lacks signing configuration')
    outcome=send(job['payload'],secret,run=True)
    persisted=store.finish(job['event_id'],job['lease_token'],outcome['success'],outcome['result'])
    return {'attempted':True,'result':outcome['result'],'persisted':persisted,'discovered':discovered}
