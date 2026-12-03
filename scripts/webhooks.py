"""Project-private webhook setup and lifecycle; dry-run by default."""
import argparse,json,os,re,secrets,sys
from pathlib import Path
import identity,auth_mode

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from resolve.webhook_config import load_config

def secret_dir():
 path=ROOT/'secrets/webhooks'
 if path.resolve()!=path.absolute():raise ValueError('Linked webhook configuration refused')
 return path

def setup(tenants):
 if not tenants or len(tenants)>100 or len(set(tenants))!=len(tenants) or any(not re.fullmatch(r'[a-z][a-z0-9-]{1,47}',t) for t in tenants):raise ValueError('Invalid tenant list')
 folder=secret_dir()
 if folder.exists():
  worker_url,worker_keys=load_config(folder/'worker.json','worker');receiver_url,receiver_keys=load_config(folder/'receiver.json','receiver')
  if worker_keys!=receiver_keys or set(worker_keys)!=set(tenants) or worker_url.split('@')[0].split(':')[-1]==receiver_url.split('@')[0].split(':')[-1]:raise ValueError('Changed or partial webhook configuration preserved')
  return
 if os.name=='nt' and sys.version_info<(3,12,4):raise ValueError('Protected mkdir requires newer Python')
 folder.parent.mkdir(exist_ok=True);folder.mkdir(mode=0o700)
 keys={tenant:secrets.token_hex(32) for tenant in sorted(tenants)}
 for role in ['worker','receiver']:
  value={'database_url':f'postgresql://resolve_{role}:{secrets.token_hex(32)}@postgres:5432/resolve','keys':keys}
  path=folder/(role+'.json')
  with path.open('x',encoding='ascii') as output:json.dump(value,output)
  os.chmod(path,0o600)

def command(*args):
 return [*identity.tls.compose_command(True),'-f',str(ROOT/'compose.identity.yaml'),'-f',str(ROOT/'compose.oidc.yaml'),'-f',str(ROOT/'compose.webhooks.yaml'),*args]

def compose(*args):return identity.run(command(*args))

def tenants():
 raw=identity.run([*identity.tls.compose_command(False),'exec','-T','postgres','psql','-U','resolve_admin','-d','resolve','-Atc','SELECT tenant_id FROM organizations ORDER BY tenant_id LIMIT 101'])
 return raw.decode().splitlines()

def start():
 setup(tenants())
 compose('config','--quiet')
 backup=identity.backup_restore('resolve')
 auth_mode.compose('oidc','--dry-run','run','-d','--rm','--no-deps','--build','migrate')
 auth_mode.compose('oidc','run','--rm','--no-deps','--build','migrate')
 compose('--dry-run','build','webhook-worker','webhook-receiver','webhook-setup')
 compose('build','webhook-worker','webhook-receiver','webhook-setup')
 compose('--dry-run','--profile','webhook-tools','run','-d','--rm','--no-deps','webhook-setup')
 compose('--profile','webhook-tools','run','--rm','--no-deps','webhook-setup','setup','--run')
 compose('--dry-run','up','-d','--no-deps','--no-build','--wait','webhook-receiver','webhook-worker')
 compose('up','-d','--no-deps','--no-build','--wait','webhook-receiver','webhook-worker')
 return {**backup,'private_services_started':True,'subscriptions_automatically_enabled':False}

def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['setup','start','status','enable','disable','retry'])
 parser.add_argument('--tenant');parser.add_argument('--event-id')
 group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true')
 args=parser.parse_args(argv)
 if not args.run:
  print(json.dumps({'dry_run':True,'action':args.action,'tenant_id':args.tenant,'event_id':args.event_id,'project':'project-resolve','host_ports':[],'external_sends':False,'enable_subscriptions':args.action=='enable'}));return 0
 try:
  if args.action=='setup':setup(tenants());result={'configuration_preserved_or_created':True}
  elif args.action=='start':result=start()
  else:
   if not args.tenant or not re.fullmatch(r'[a-z][a-z0-9-]{1,47}',args.tenant):raise ValueError('Tenant required')
   control_args=[args.action,'--tenant',args.tenant]
   if args.event_id:control_args+=['--event-id',args.event_id]
   preview=json.loads(compose('--profile','webhook-tools','run','--rm','--no-deps','webhook-setup',*control_args))
   result=preview if args.action=='status' else json.loads(compose('--profile','webhook-tools','run','--rm','--no-deps','webhook-setup',*control_args,'--run'))
  print(json.dumps(result));return 0
 except Exception:
  print('Webhook operation failed; configuration and data preserved, raw details withheld.');return 1

if __name__=='__main__':raise SystemExit(main())
