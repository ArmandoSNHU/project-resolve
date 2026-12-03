"""Initialize only the two pre-created webhook roles; never rotate an active role."""
import argparse,json,os,re
from uuid import UUID
from urllib.parse import urlsplit
import psycopg
from psycopg import sql
from .webhook_config import load_config

def ensure_roles(admin_url,configs):
 for role in ('worker','receiver'):
  url,_=configs[role];name='resolve_'+role
  with psycopg.connect(admin_url,connect_timeout=3) as conn:
   row=conn.execute('SELECT rolsuper,rolbypassrls,rolcreatedb,rolcreaterole,rolinherit,rolcanlogin FROM pg_roles WHERE rolname=%s',(name,)).fetchone()
   if not row or any(row[:5]):raise ValueError('Unexpected service role privileges')
   if conn.execute('SELECT count(*) FROM pg_auth_members WHERE member=(SELECT oid FROM pg_roles WHERE rolname=%s)',(name,)).fetchone()[0]:raise ValueError('Service role memberships refused')
   if not row[5]:
    conn.execute(sql.SQL('ALTER ROLE {} LOGIN PASSWORD {}').format(sql.Identifier(name),sql.Literal(urlsplit(url).password)))
  # Existing login must match saved configuration. No fallback password reset.
  with psycopg.connect(url,connect_timeout=3) as runtime:
   if runtime.execute('SELECT current_user').fetchone()[0]!=name:raise ValueError('Unexpected service identity')
 return {'service_roles_verified':2,'existing_passwords_preserved':True}

def control(admin_url,action,tenant,event_id=None,*,run=False):
 if action not in ('status','enable','disable','retry') or not isinstance(tenant,str) or not re.fullmatch(r'[a-z][a-z0-9-]{1,47}',tenant):raise ValueError('Invalid operator scope')
 if action=='retry':event_id=UUID(event_id)
 elif event_id is not None:raise ValueError('Unexpected event identifier')
 with psycopg.connect(admin_url,connect_timeout=3) as conn:
  conn.execute("SET LOCAL statement_timeout='5s'")
  organization=conn.execute('SELECT id FROM organizations WHERE tenant_id=%s FOR UPDATE',(tenant,)).fetchone()
  if not organization:raise ValueError('Unknown tenant')
  current=conn.execute('SELECT enabled FROM webhook_subscriptions WHERE tenant_id=%s',(tenant,)).fetchone()
  enabled=bool(current and current[0]);eligible=True
  if action=='retry':
   row=conn.execute('SELECT status FROM webhook_deliveries WHERE tenant_id=%s AND event_id=%s FOR UPDATE',(tenant,event_id)).fetchone()
   eligible=bool(row and row[0]=='dead')
  counts=dict(conn.execute('SELECT status,count(*) FROM webhook_deliveries WHERE tenant_id=%s GROUP BY status',(tenant,)).fetchall())
  preview={'dry_run':not run,'action':action,'tenant_id':tenant,'enabled':enabled,'eligible':eligible,'deliveries':counts}
  if not run or action=='status':return preview
  changed=False
  if action=='enable' and not enabled:
   conn.execute('INSERT INTO webhook_subscriptions(tenant_id,enabled) VALUES (%s,true) ON CONFLICT(tenant_id) DO UPDATE SET enabled=true,updated_at=now()',(tenant,));changed=True
  elif action=='disable' and enabled:
   conn.execute('UPDATE webhook_subscriptions SET enabled=false,updated_at=now() WHERE tenant_id=%s',(tenant,));changed=True
  elif action=='retry' and eligible:
   conn.execute("UPDATE webhook_deliveries SET status='pending',attempts=0,next_attempt_at=now(),last_result=NULL,updated_at=now() WHERE tenant_id=%s AND event_id=%s AND status='dead'",(tenant,event_id));changed=True
  if changed:
   conn.execute("SELECT set_config('app.actor_issuer','local-webhook-operator',true),set_config('app.actor_subject','webhook-operator',true),set_config('app.actor_role','operator',true)")
   conn.execute('INSERT INTO audit_events(tenant_id,action,resource_id) VALUES (%s,%s,%s)',(tenant,'webhook.'+action,event_id or organization[0]))
  return {**preview,'enabled':action=='enable' if action in ('enable','disable') else enabled,'changed':changed}

def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',nargs='?',default='setup',choices=['setup','status','enable','disable','retry'])
 parser.add_argument('--tenant');parser.add_argument('--event-id');parser.add_argument('--run',action='store_true');args=parser.parse_args(argv)
 try:
  if args.action=='setup':
   if not args.run:print(json.dumps({'dry_run':True,'action':'setup'}));return 0
   configs={role:load_config('/run/webhooks/'+role+'.json',role) for role in ('worker','receiver')}
   if configs['worker'][1]!=configs['receiver'][1]:raise ValueError('Signing configurations differ')
   result=ensure_roles(os.environ['ADMIN_DATABASE_URL'],configs)
  else:result=control(os.environ['ADMIN_DATABASE_URL'],args.action,args.tenant,args.event_id,run=args.run)
  print(json.dumps(result));return 0
 except Exception:
  print('Webhook role setup failed; existing credentials preserved, details withheld.');return 1

if __name__=='__main__':raise SystemExit(main())
