"""Tenant-scoped Kubernetes webhook operator. Preview default; owned database only."""
import argparse,json,re
from uuid import UUID
import kube,kube_app,kube_backup

def query(action,tenant,event_id=None,*,run=False):
 if action not in ('status','enable','disable','retry') or not isinstance(tenant,str) or not re.fullmatch(r'[a-z][a-z0-9-]{1,47}',tenant):raise ValueError('Invalid scope')
 if action=='retry':event_id=str(UUID(event_id))
 elif event_id is not None:raise ValueError('Unexpected event')
 # Only whitelist-validated slugs, canonical UUIDs and fixed action names enter SQL.
 scope="tenant_id='"+tenant+"'";mutate=run and action!='status'
 parts=['BEGIN;']
 if not mutate:parts.append('SET TRANSACTION READ ONLY;')
 parts.append("SET LOCAL statement_timeout='5s';")
 parts.append("DO $$ BEGIN IF NOT EXISTS(SELECT 1 FROM organizations WHERE "+scope+") THEN RAISE EXCEPTION 'Unknown tenant'; END IF; END $$;")
 if mutate:
  parts.append('SELECT id FROM organizations WHERE '+scope+' FOR UPDATE;')
  parts.append("SELECT set_config('app.actor_issuer','local-kubernetes-webhook-operator',true),set_config('app.actor_subject','webhook-operator',true),set_config('app.actor_role','operator',true);")
  if action=='enable':
   change="INSERT INTO webhook_subscriptions(tenant_id,enabled) VALUES ('"+tenant+"',true) ON CONFLICT(tenant_id) DO UPDATE SET enabled=true,updated_at=now() WHERE NOT webhook_subscriptions.enabled RETURNING tenant_id"
  elif action=='disable':change='UPDATE webhook_subscriptions SET enabled=false,updated_at=now() WHERE '+scope+' AND enabled RETURNING tenant_id'
  else:change="UPDATE webhook_deliveries SET status='pending',attempts=0,next_attempt_at=now(),last_result=NULL,updated_at=now() WHERE "+scope+" AND event_id='"+event_id+"'::uuid AND status='dead' RETURNING tenant_id"
  resource="'"+event_id+"'::uuid" if action=='retry' else 'o.id'
  parts.append("WITH changed AS ("+change+"), audited AS (INSERT INTO audit_events(tenant_id,action,resource_id) SELECT c.tenant_id,'webhook."+action+"',"+resource+" FROM changed c JOIN organizations o ON o.tenant_id=c.tenant_id RETURNING id) SELECT json_build_object('changed',(SELECT count(*) FROM audited)>0);")
 eligible="EXISTS(SELECT 1 FROM webhook_deliveries WHERE "+scope+" AND event_id='"+event_id+"'::uuid AND status='dead')" if action=='retry' else 'true'
 parts.append("SELECT json_build_object('dry_run',"+('false' if run else 'true')+",'action','"+action+"','tenant_id','"+tenant+"','enabled',COALESCE((SELECT enabled FROM webhook_subscriptions WHERE "+scope+"),false),'eligible',"+eligible+",'deliveries',COALESCE((SELECT json_object_agg(status,n) FROM (SELECT status,count(*) n FROM webhook_deliveries WHERE "+scope+" GROUP BY status) counts),'{}'::json));")
 parts.append('COMMIT;');return '\n'.join(parts)

def parse_result(raw):
 result={}
 for line in raw.splitlines():
  if line.startswith('{'):result.update(json.loads(line))
 if 'enabled' not in result:raise ValueError('Missing operator result')
 return result

def execute(action,tenant,event_id=None):
 preview=query(action,tenant,event_id,run=False)
 kube_app.guard();record=kube_app.state()
 job=json.loads(kube.raw_kubectl('get','job','migrate-v10','-o','json'))
 if job['metadata']['uid']!=record['resources'].get('Job/migrate-v10') or job.get('status',{}).get('succeeded')!=1:raise ValueError('Owned completed migration required')
 if kube_backup.sql('resolve','SELECT max(version) FROM schema_migrations')!='10':raise ValueError('Schema10 required')
 print(json.dumps(parse_result(kube_backup.sql('resolve',preview))),flush=True)
 return parse_result(kube_backup.sql('resolve',query(action,tenant,event_id,run=True)))

def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['status','enable','disable','retry']);parser.add_argument('--tenant',required=True);parser.add_argument('--event-id')
 group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true');args=parser.parse_args(argv)
 try:
  query(args.action,args.tenant,args.event_id)
  if not args.run:print(json.dumps({'dry_run':True,'action':args.action,'tenant_id':args.tenant,'cluster_accessed':False}));return 0
  print(json.dumps(execute(args.action,args.tenant,args.event_id)));return 0
 except Exception:print('Kubernetes webhook operation failed; details withheld; retained data/configuration preserved.');return 1

if __name__=='__main__':raise SystemExit(main())
