"""Project-only isolated faults and internal read-only probes. Dry-run default."""
import argparse,json,os,subprocess,sys
from pathlib import Path
import identity,webhooks
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'diagnostics'))
import fixture,probe

def command(*args):return [*webhooks.command(),'-f',str(ROOT/'compose.diagnostics.yaml'),*args]
def docker(*args):
 endpoint='npipe:////./pipe/docker_engine' if os.name=='nt' else 'unix:///var/run/docker.sock'
 return identity.run(['docker','--host',endpoint,*args])
def compose(*args):return identity.run(command(*args))

def validate_network(network,name,owners):
 labels=network.get('Labels') or {}
 if network.get('Internal') is not True or labels.get('com.docker.compose.project')!='project-resolve' or labels.get('com.docker.compose.network')!=name:raise ValueError('Unowned network')
 if any(owners.get(cid)!='project-resolve' for cid in (network.get('Containers') or {})):raise ValueError('Unrelated network attachment')

def guard_network(name,optional=False):
 if name not in ('diagnostics','data'):raise ValueError('Unknown network')
 ids=docker('network','ls','--filter','name=^project-resolve_'+name+'$','--format','{{.ID}}').decode().splitlines()
 if not ids and optional:return None
 if len(ids)!=1:raise ValueError('Expected owned network')
 network=json.loads(docker('network','inspect',ids[0]))[0];owners={}
 for cid in (network.get('Containers') or {}):owners[cid]=(json.loads(docker('inspect',cid))[0]['Config'].get('Labels') or {}).get('com.docker.compose.project')
 validate_network(network,name,owners);return network['Id']

def validate_target(value,network):
 host=value['HostConfig'];networks=value['NetworkSettings']['Networks']
 if not value['State']['Running'] or value.get('Mounts') or host.get('Privileged') or host.get('PortBindings') or not host.get('ReadonlyRootfs') or value['Config']['User']!='10003:10003':raise ValueError('Unsafe target configuration')
 if len(networks)!=1 or next(iter(networks.values()))['NetworkID']!=network:raise ValueError('Target network differs')
 if host.get('CapAdd') or host.get('CapDrop')!=['ALL'] or host.get('SecurityOpt')!=['no-new-privileges:true']:raise ValueError('Target security options differ')
 if host.get('Memory')!=67108864 or host.get('NanoCpus')!=250000000 or host.get('PidsLimit')!=32:raise ValueError('Target bounds differ')
 if host.get('PidMode') or host.get('UTSMode') or host.get('IpcMode') not in ('','private') or host.get('Devices') or host.get('DeviceRequests'):raise ValueError('Host namespace or device access refused')
 if host.get('Tmpfs')!={'/tmp':'size=16m,mode=1777'}:raise ValueError('Target temporary storage differs')

def guard_target():
 network=guard_network('diagnostics')
 ids=docker('ps','-a','--filter','label=com.docker.compose.project=project-resolve','--filter','label=com.docker.compose.service=diagnostic-target','--format','{{.ID}}').decode().splitlines()
 if len(ids)!=1:raise ValueError('Expected single owned diagnostic target')
 value=json.loads(docker('inspect',ids[0]))[0];validate_target(value,network)
 return value['Id']

def execute(action,target='fixture',mode=None):
 if action=='start':
  guard_network('diagnostics',optional=True)
  compose('config','--quiet');compose('--dry-run','build','diagnostic-target');compose('build','diagnostic-target')
  compose('--dry-run','up','-d','--no-deps','--no-build','--wait','diagnostic-target')
  compose('up','-d','--no-deps','--no-build','--wait','diagnostic-target');guard_target()
  return {'started':True,'host_ports':[],'network':'project-resolve_diagnostics'},0
 if action in ('mode','reset','status'):
  if action=='mode' and mode not in fixture.MODES:raise ValueError('Unknown mode')
  guard_target()
  args=['status'] if action=='status' else ['mode','--mode','healthy' if action=='reset' else mode]
  return json.loads(compose('exec','-T','diagnostic-target','python','fixture.py',*args)),0
 if action=='probe':
  profile='fixture' if target in probe.TARGETS['fixture'] else 'internal';probe.target(profile,target)
  if profile=='fixture':guard_target()
  else:guard_network('data')
  service='diagnostic-probe' if profile=='fixture' else 'internal-probe'
  args=('--profile','diagnostic-tools','run','--rm','--no-deps','--pull','never','-T',service,'python','probe.py','--target',target,'--run')
  result=subprocess.run(command(*args),cwd=ROOT,env=identity.environment(),capture_output=True,timeout=45)
  if result.returncode not in (0,1) or len(result.stdout)>16384:raise ValueError('Probe failed')
  value=json.loads(result.stdout)
  if not isinstance(value,dict) or value.get('target')!=target or type(value.get('ok')) is not bool or result.returncode!=(0 if value['ok'] else 1):raise ValueError('Invalid probe output')
  return value,result.returncode
 raise ValueError('Unknown action')

def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['start','probe','mode','reset','status']);parser.add_argument('--target',choices=[*probe.TARGETS['fixture'],*probe.TARGETS['internal']],default='fixture');parser.add_argument('--mode',choices=fixture.MODES)
 group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true');args=parser.parse_args(argv)
 if (args.action=='mode')!=(args.mode is not None):parser.error('--mode is required only for mode action')
 if not args.run:print(json.dumps({'dry_run':True,'action':args.action,'target':args.target,'mode':args.mode,'project':'project-resolve','host_ports':[]}));return 0
 try:value,code=execute(args.action,args.target,args.mode);print(json.dumps(value));return code
 except Exception:print(json.dumps({'ok':False,'error':'isolated_diagnostic_operation_failed','details_withheld':True}));return 1

if __name__=='__main__':raise SystemExit(main())
