"""Owned namespace admission controls; preview default, no persisted test pods."""
import argparse,hashlib,json,subprocess
from datetime import datetime,timezone
import kube,kube_app,kube_resources as resources,kube_tools

CASES=('allowed','privileged','hostnetwork','seccomp','quota')
def quota():return resources.namespace_quota()

def audit_pod(pod):
 spec=pod['spec'];security=spec.get('securityContext',{})
 if spec.get('automountServiceAccountToken') is not False or any(spec.get(k) for k in ('hostNetwork','hostPID','hostIPC')):raise ValueError('Host access or ambient token refused')
 if security.get('runAsNonRoot') is not True or security.get('runAsUser')==0 or security.get('seccompProfile')!={'type':'RuntimeDefault'}:raise ValueError('Pod hardening differs')
 allowed_volumes={'configMap','csi','downwardAPI','emptyDir','ephemeral','persistentVolumeClaim','projected','secret'}
 if any(not (set(v)-{'name'}) or not (set(v)-{'name'})<=allowed_volumes for v in spec.get('volumes',[])):raise ValueError('Volume type refused')
 for c in spec.get('containers',[])+spec.get('initContainers',[])+spec.get('ephemeralContainers',[]):
  s=c.get('securityContext',{})
  if s.get('privileged') or s.get('allowPrivilegeEscalation') is not False or s.get('capabilities')!={'drop':['ALL']} or s.get('runAsUser')==0 or s.get('runAsNonRoot') is False:raise ValueError('Container hardening differs')
  if s.get('seccompProfile',security['seccompProfile'])!={'type':'RuntimeDefault'}:raise ValueError('Container seccomp differs')
  if s.get('procMount','Default')!='Default' or any(p.get('hostPort',0)!=0 for p in c.get('ports',[])):raise ValueError('Container host access refused')

def pods():return json.loads(kube.raw_kubectl('get','pods','-o','json'))['items']
def install():
 kube_app.guard();existing=pods()
 for pod in existing:audit_pod(pod)
 record=kube_app.state();kube_app.apply(quota(),record)
 kube.namespace()
 return {'installed':True,'audited_existing_pods':len(existing),'workloads_changed':False,'namespace_policy':'restricted:v1.37','quota':'lab-budget'}

def fixture(case):
 if case not in CASES:raise ValueError('Unknown admission case')
 pod={'apiVersion':'v1','kind':'Pod','metadata':{'name':'policy-'+case,'namespace':kube.NAME},'spec':{'automountServiceAccountToken':False,'restartPolicy':'Never','securityContext':{'runAsNonRoot':True,'runAsUser':10003,'seccompProfile':{'type':'RuntimeDefault'}},'containers':[{'name':'fixture','image':resources.IMAGES['redis'],'imagePullPolicy':'Never','securityContext':{'allowPrivilegeEscalation':False,'capabilities':{'drop':['ALL']}},'resources':{'requests':{'cpu':'10m','memory':'16Mi'},'limits':{'cpu':'100m','memory':'32Mi'}}}]}}
 if case=='privileged':pod['spec']['containers'][0]['securityContext'].update(privileged=True,runAsUser=0,allowPrivilegeEscalation=True)
 elif case=='hostnetwork':pod['spec']['hostNetwork']=True
 elif case=='seccomp':pod['spec']['securityContext'].pop('seccompProfile')
 elif case=='quota':
  for part in ('requests','limits'):pod['spec']['containers'][0]['resources'][part]['cpu']='4'
 return pod

def invoke(args,value):
 binary=kube_tools.binary('kubectl')
 if hashlib.sha256(binary.read_bytes()).hexdigest()!=kube_tools.pins()['kubectl']['sha256']:raise ValueError('Tool checksum differs')
 return subprocess.run([str(binary),'--kubeconfig',str(kube.kubeconfig()),'--context',kube.CONTEXT,'--namespace',kube.NAME,'--request-timeout=10s',*args],input=json.dumps(value).encode(),capture_output=True,timeout=30,cwd=kube.ROOT,env=kube_tools.environment())

def admission(case):
 value=fixture(case);kube_app.guard()
 return invoke(['create','--dry-run=server','-f','-','-o','name'],value)

def accepted_result(case,result):
 if len(result.stdout)+len(result.stderr)>65536:return False
 if case=='allowed':return result.returncode==0 and result.stdout.strip()==b'pod/policy-allowed'
 text=result.stderr.decode(errors='replace')
 if result.returncode!=1 or '(Forbidden)' not in text or ('pods "policy-'+case+'" is forbidden:') not in text:return False
 if case=='quota':return 'exceeded quota: lab-budget,' in text and 'requests.cpu' in text
 marker={'privileged':'privileged','hostnetwork':'hostNetwork','seccomp':'seccompProfile'}.get(case)
 if not marker or 'violates PodSecurity "restricted:v1.37":' not in text:return False
 reason=text.split('violates PodSecurity "restricted:v1.37":',1)[1]
 return marker in reason

def verify():
 kube_app.guard();record=kube_app.state();desired=quota()
 current=json.loads(kube.raw_kubectl('get','resourcequota','lab-budget','-o','json'))
 resources.validate_existing(desired,current,record['resources'].get('ResourceQuota/lab-budget'))
 if current.get('status',{}).get('hard')!=desired['spec']['hard']:raise ValueError('Quota not reconciled')
 namespace=json.loads(kube.raw_kubectl('get','namespace',kube.NAME,'-o','json'))
 if any(namespace['metadata'].get('labels',{}).get(k)!=v for k,v in kube.namespace_manifest()['metadata']['labels'].items()):raise ValueError('Namespace policy differs')
 existing=pods()
 for pod in existing:audit_pod(pod)
 results=[]
 for case in CASES:
  result=admission(case)
  if not accepted_result(case,result):raise ValueError('Admission acceptance failed: '+case)
  results.append({'case':case,'verified':True,'outcome':'admitted' if case=='allowed' else 'rejected','server_dry_run':True})
 return {'checked_at':datetime.now(timezone.utc).isoformat(),'checks':results,'existing_pods_audited':len(existing),'quota_used':current['status'].get('used',{}),'namespace_policy':'restricted:v1.37','fixture_pods_persisted':0,'workloads_changed':False}

def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['install','verify']);group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true');args=parser.parse_args(argv)
 if not args.run:print(json.dumps({'dry_run':True,'action':args.action,'namespace':kube.NAME,'namespace_policy':'restricted:v1.37','quota':quota()['spec']['hard']}));return 0
 try:print(json.dumps(install() if args.action=='install' else verify()));return 0
 except Exception:print(json.dumps({'ok':False,'error':'namespace_policy_operation_failed','details_withheld':True}));return 1
if __name__=='__main__':raise SystemExit(main())
