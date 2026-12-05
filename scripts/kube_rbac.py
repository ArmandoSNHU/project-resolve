"""Fixed namespace diagnostic RBAC; dry default, no tokens or workload mutation."""
import argparse,hashlib,json,subprocess
from datetime import datetime,timezone
import kube,kube_app,kube_resources,kube_tools

PRINCIPAL='system:serviceaccount:project-resolve:diagnostic-reader'
def manifests():return kube_resources.diagnostic_rbac()

def guard_resources():
 record=kube_app.state()
 for item in manifests():
  kind=item['kind'];name=item['metadata']['name']
  current=json.loads(kube.raw_kubectl('get',kind,name,'-o','json'))
  kube_resources.validate_existing(item,current,record['resources'].get(kind+'/'+name))

def install():
 kube_app.guard();record=kube_app.state()
 for item in manifests():kube_app.apply(item,record)
 guard_resources()
 return {'installed':True,'resources':3,'namespace':kube.NAME,'persistent_tokens_created':0,'workloads_changed':False}

def cases():
 return [
  {'name':'pods_read','args':['get','pods','-o','name'],'expect':'allowed','resource':'pods'},
  {'name':'services_read','args':['get','services','-o','name'],'expect':'allowed','resource':'services'},
  {'name':'secrets_denied','args':['get','secrets','-o','name'],'expect':'forbidden','resource':'secrets','verb':'list','namespace':kube.NAME},
  {'name':'other_namespace_denied','args':['get','pods','--namespace=default','-o','name'],'expect':'forbidden','resource':'pods','verb':'list','namespace':'default'},
  {'name':'deployment_patch_denied','args':['patch','deployment','api','--type=merge','--patch={"spec":{"replicas":1}}','--dry-run=server','-o','name'],'expect':'forbidden','resource':'deployments','verb':'patch','namespace':kube.NAME},
  {'name':'exec_denied','args':['auth','can-i','create','pods','--subresource=exec'],'expect':'no','resource':'pods/exec'},
  {'name':'portforward_denied','args':['auth','can-i','create','pods','--subresource=portforward'],'expect':'no','resource':'pods/portforward'}]

def request(case):
 if case not in cases():raise ValueError('Unapproved acceptance request')
 kube_app.guard()
 binary=kube_tools.binary('kubectl')
 if hashlib.sha256(binary.read_bytes()).hexdigest()!=kube_tools.pins()['kubectl']['sha256']:raise ValueError('Tool checksum differs')
 args=[str(binary),'--kubeconfig',str(kube.kubeconfig()),'--context',kube.CONTEXT,'--namespace',kube.NAME,'--request-timeout=10s','--as='+PRINCIPAL]
 args+=['--as-group='+group for group in ('system:serviceaccounts','system:serviceaccounts:project-resolve','system:authenticated')]
 return subprocess.run([*args,*case['args']],cwd=kube.ROOT,env=kube_tools.environment(),capture_output=True,timeout=30)

def denied(result,resource,verb,namespace):
 text=result.stderr.decode(errors='replace')
 return result.returncode==1 and '(Forbidden)' in text and ('User "'+PRINCIPAL+'"') in text and ('cannot '+verb+' resource "'+resource+'"') in text and ('in the namespace "'+namespace+'"') in text

def verify():
 kube_app.guard();guard_resources();records=[]
 for case in cases():
  result=request(case)
  if len(result.stdout)+len(result.stderr)>65536:raise ValueError('Oversized response')
  expected=case['expect']
  good=(result.returncode==0 and bool(result.stdout.strip())) if expected=='allowed' else (denied(result,case['resource'],case['verb'],case['namespace']) if expected=='forbidden' else result.returncode==1 and result.stdout.strip()==b'no')
  if not good:raise ValueError('Authorization acceptance failed; raw output withheld')
  records.append({'check':case['name'],'expected':expected,'verified':True,'exit_code':result.returncode})
 return {'checked_at':datetime.now(timezone.utc).isoformat(),'namespace':kube.NAME,'principal':PRINCIPAL,'method':'administrator impersonation with service-account groups','checks':records,'persistent_tokens_created':0,'mutation_checks_server_dry_run':True}

def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['install','verify']);group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true');args=parser.parse_args(argv)
 if not args.run:print(json.dumps({'dry_run':True,'action':args.action,'namespace':kube.NAME,'resources':['ServiceAccount/diagnostic-reader','Role/diagnostic-reader','RoleBinding/diagnostic-reader'],'persistent_tokens_created':0}));return 0
 try:print(json.dumps(install() if args.action=='install' else verify()));return 0
 except Exception:print(json.dumps({'ok':False,'error':'diagnostic_rbac_operation_failed','details_withheld':True}));return 1
if __name__=='__main__':raise SystemExit(main())
