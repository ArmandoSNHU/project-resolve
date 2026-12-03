"""Upgrade only the retained owned K1 deployment to schema10 integrations; dry-run default."""
import argparse,base64,copy,json,os,re,secrets,sys
from pathlib import Path
import kube,kube_app,kube_backup,kube_forward

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from resolve.webhook_config import load_config

def folder():
 path=ROOT/'secrets/kubernetes/integrations'
 if path.resolve()!=path.absolute():raise ValueError('Linked integration directory refused')
 return path

def setup(tenants):
 if not tenants or len(tenants)>100 or len(set(tenants))!=len(tenants) or any(not re.fullmatch(r'[a-z][a-z0-9-]{1,47}',t) for t in tenants):raise ValueError('Invalid tenant roster')
 path=folder()
 if path.exists():
  worker_url,worker=load_config(path/'worker.json','worker');receiver_url,receiver=load_config(path/'receiver.json','receiver')
  if worker!=receiver or set(worker)!=set(tenants) or worker_url.split('@')[0].split(':')[-1]==receiver_url.split('@')[0].split(':')[-1]:raise ValueError('Changed configuration preserved')
  return
 if os.name=='nt' and sys.version_info<(3,12,4):raise ValueError('Protected directory requires newer Python')
 path.parent.mkdir(mode=0o700,parents=True,exist_ok=True);path.mkdir(mode=0o700)
 keys={tenant:secrets.token_hex(32) for tenant in sorted(tenants)}
 for role in ('worker','receiver'):
  target=path/(role+'.json')
  with target.open('x',encoding='ascii') as output:json.dump({'database_url':f'postgresql://resolve_{role}:{secrets.token_hex(32)}@postgres:5432/resolve','keys':keys},output)
  os.chmod(target,0o600)

def secret_objects():
 result=[]
 for role in ('worker','receiver'):
  path=folder()/(role+'.json');load_config(path,role)
  result.append({'apiVersion':'v1','kind':'Secret','metadata':kube_app.resources.metadata('webhook-'+role+'-v1'),'type':'Opaque','immutable':True,
    'data':{'config.json':base64.b64encode(path.read_bytes()).decode()}})
 return result

def manifests(api_image):
 r=kube_app.resources
 if not re.fullmatch(r'resolve-api:k1-[a-z0-9-]+',api_image):raise ValueError('Unapproved image')
 job=r.workload('Job','migrate-v10',api_image,10001,'256Mi','1',command=['python','-c',"from resolve.migrate import main; main(); from resolve.webhook_operator import main as setup; raise SystemExit(setup(['setup','--run']))"],
  env=[r.secret('ADMIN_DATABASE_URL','admin-url'),r.secret('APP_DB_PASSWORD','app')])
 pod=job['spec']['template']['spec'];pod['volumes']=[{'name':'configs','projected':{'defaultMode':288,'sources':[
  {'secret':{'name':'webhook-worker-v1','items':[{'key':'config.json','path':'worker.json'}]}},
  {'secret':{'name':'webhook-receiver-v1','items':[{'key':'config.json','path':'receiver.json'}]}}]}}]
 pod['containers'][0]['volumeMounts']=[{'name':'configs','mountPath':'/run/webhooks/'+role+'.json','subPath':role+'.json','readOnly':True} for role in ('worker','receiver')]
 items=[job,r.resource('Service','webhook-receiver',{'type':'ClusterIP','selector':{'app':'webhook-receiver'},'ports':[{'name':'http','port':8090,'targetPort':8090}]})]
 for role in ('receiver','worker'):
  if role=='receiver':
   command=['uvicorn','resolve.webhook_service:receiver_app','--factory','--host','0.0.0.0','--port','8090','--no-access-log'];ready=r.probe(8090,'/health/ready');live=r.probe(8090,'/health/live')
  else:
   command=['python','-m','resolve.webhook_service','--run'];ready={'exec':{'command':['python','-m','resolve.webhook_service','--health']},'periodSeconds':5,'timeoutSeconds':6,'failureThreshold':6};live={**ready,'initialDelaySeconds':20}
  item=r.workload('Deployment','webhook-'+role,api_image,10001,'128Mi','500m',command=command,readinessProbe=ready,livenessProbe=live)
  item['spec']['template']['spec']['containers'][0]['securityContext']['readOnlyRootFilesystem']=True
  r.volume(item,'config',{'secret':{'secretName':'webhook-'+role+'-v1','defaultMode':288}},'/run/secrets')
  item['spec']['template']['spec']['containers'][0]['volumeMounts'][-1].update({'mountPath':'/run/secrets/resolve-webhooks.json','subPath':'config.json'})
  r.volume(item,'tmp',{'emptyDir':{'medium':'Memory','sizeLimit':'16Mi'}},'/tmp');items.append(item)
 for item in items:r.validate(item)
 return items

def schema_compatible():
 versions={int(path.name.split('_',1)[0]) for path in (ROOT/'backend/migrations').glob('[0-9]*_*.sql')}
 if versions!=set(range(1,11)):raise ValueError('This upgrade supports exactly migrations1 through10')

def validate_baseline(version,initializer,saved_uid):
 if version not in (6,10) or not saved_uid or initializer.get('metadata',{}).get('uid')!=saved_uid or initializer.get('status',{}).get('succeeded')!=1:raise ValueError('Owned successful K1 initialization and schema6/10 required')

def image_patch(desired,current,saved_uid,images):
 kube_app.resources.validate_existing(desired,current,saved_uid)
 if desired['kind']!='Deployment' or desired['metadata']['name'] not in ('api','web'):raise ValueError('Only owned core deployments supported')
 wanted=copy.deepcopy(desired['spec']);actual=copy.deepcopy(current['spec'])
 containers=actual['template']['spec']['containers'];new=wanted['template']['spec']['containers']
 if len(containers)!=1 or len(new)!=1:raise ValueError('Unexpected containers')
 # Kubernetes omits the default false readOnly field on writable mounts.
 for mount in containers[0].get('volumeMounts',[]):mount.setdefault('readOnly',False)
 old_image=containers[0]['image'];new_image=new[0]['image']
 if old_image not in images or new_image not in images:raise ValueError('Unrecorded image refused')
 new[0]['image']=old_image
 def subset(left,right):
  if isinstance(left,dict):return isinstance(right,dict) and all(k in right and subset(v,right[k]) for k,v in left.items())
  if isinstance(left,list):return isinstance(right,list) and len(left)==len(right) and all(subset(a,b) for a,b in zip(left,right))
  return type(left)==type(right) and left==right
 if not subset(wanted,actual):raise ValueError('Configuration drift requires review')
 for field in current['metadata'].get('managedFields',[]):
  owned=field.get('fieldsV1',{}).get('f:spec',{}).get('f:template',{}).get('f:spec',{}).get('f:containers',{})
  if any('f:image' in value for value in owned.values()) and field.get('manager') not in ('kubectl-create','resolve-k1'):raise ValueError('Unrelated image owner refused')
 revision=current['metadata'].get('resourceVersion')
 if not revision:raise ValueError('Missing resource version')
 if old_image==new_image:return []
 path='/spec/template/spec/containers/0/image'
 return [{'op':'test','path':'/metadata/uid','value':saved_uid},{'op':'test','path':'/metadata/resourceVersion','value':revision},{'op':'test','path':path,'value':old_image},{'op':'replace','path':path,'value':new_image}]

def update_image(item,record):
 kube_app.guard();name=item['metadata']['name']
 current=json.loads(kube.raw_kubectl('get','deployment',name,'--show-managed-fields=true','-o','json'))
 operations=image_patch(item,current,record['resources'].get('Deployment/'+name),record['images'])
 if operations:
  args=('patch','deployment',name,'--type=json','--field-manager=resolve-k1','-p',json.dumps(operations))
  kube.raw_kubectl(*args,'--dry-run=server');kube_app.guard();kube.raw_kubectl(*args)

def deploy():
 schema_compatible();kube_app.guard();record=kube_app.state()
 initializer=json.loads(kube.raw_kubectl('get','job','initialize-v1','-o','json'))
 version=int(kube_backup.sql('resolve','SELECT max(version) FROM schema_migrations'))
 validate_baseline(version,initializer,record['resources'].get('Job/initialize-v1'))
 if int(kube_backup.sql('resolve','SELECT count(*) FROM schema_migrations'))!=version:raise ValueError('Migration history has gaps')
 before=kube_backup.counts('resolve','resolve')
 for database in ('resolve','keycloak'):
  result=kube_backup.backup_restore(database);print(json.dumps(result),flush=True)
 tenants=kube_backup.sql('resolve','SELECT tenant_id FROM organizations ORDER BY tenant_id LIMIT 101').splitlines();setup(tenants)
 kube_app.build_images(record)
 for item in secret_objects():kube_app.apply(item,record)
 items=manifests(record['api_image']);job=next(item for item in items if item['kind']=='Job')
 kube_app.apply(job,record);kube_app.wait('Job','migrate-v10')
 if kube_backup.sql('resolve','SELECT max(version) FROM schema_migrations')!='10':raise ValueError('Migration completion not verified')
 if kube_backup.counts('resolve','resolve')!=before:raise ValueError('Existing data counts changed during migration')
 for item in items:
  if item['kind']=='Service':kube_app.apply(item,record)
 for name in ('webhook-receiver','webhook-worker'):
  kube_app.apply(next(item for item in items if item['kind']=='Deployment' and item['metadata']['name']==name),record);kube_app.wait('Deployment',name)
 core=kube_app.resources.manifests(record['api_image'],record['web_image'])
 for name in ('api','web'):
  item=next(item for item in core if item['kind']=='Deployment' and item['metadata']['name']==name)
  update_image(item,record);kube_app.apply(item,record);kube_app.wait('Deployment',name)
 after_initializer=json.loads(kube.raw_kubectl('get','job','initialize-v1','-o','json'))
 if after_initializer['metadata']['uid']!=initializer['metadata']['uid'] or after_initializer['spec']!=initializer['spec']:raise ValueError('Original initializer changed')
 return {'schema':10,'existing_data_counts_preserved':True,'counts':before,'private_workloads_ready':True,'initialize_v1_unchanged':True,'subscriptions_enabled_automatically':False,'forward_recovery_required':True}

def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['deploy']);group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true');args=parser.parse_args(argv)
 if not args.run:print(json.dumps({'dry_run':True,'target_schema':10,'namespace':'project-resolve','new_job':'migrate-v10','preserve_initialize_v1':True,'backup_databases':['resolve','keycloak'],'new_host_ports':[]}));return 0
 try:print(json.dumps(deploy()));return 0
 except Exception:print('Kubernetes integration upgrade failed; existing resources/configuration preserved; raw details withheld.');return 1

if __name__=='__main__':raise SystemExit(main())
