"""Fixed local metrics stack lifecycle and verification. Dry-run default."""
import argparse,base64,http.client,json,os,re,secrets,socket,ssl,time
from pathlib import Path
import identity,webhooks,selection,isolated_diagnostics as docker
ROOT=Path(__file__).resolve().parents[1]
PROMETHEUS_IMAGE='prom/prometheus:v3.16.0@sha256:e04987641b57704f408e31f6373ba4138ecf27cb4a165d24aabb6c38fddd0f06'
GRAFANA_IMAGE='grafana/grafana:13.3.2@sha256:81556409ba48b2b922e0adb69a2511337d8ba7578f11962eefa6149a2d815101'
PREFIX='/api/datasources/proxy/uid/resolve-prometheus'
PATHS=('/api/health','/api/dashboards/uid/resolve-overview',PREFIX+'/api/v1/query?query=up%7Bjob%3D%22resolve-api%22%7D',PREFIX+'/api/v1/alerts',PREFIX+'/api/v1/status/flags')
RANGE_PREFIX=PREFIX+'/api/v1/query_range?query=up%7Bjob%3D%22resolve-api%22%7D&start='
def history_path(start,end):
 if type(start) is not int or type(end) is not int or not 0<end-start<=600 or end>time.time()+5 or start<time.time()-3600:raise ValueError('History window refused')
 return RANGE_PREFIX+str(start)+'&end='+str(end)+'&step=5'
def allowed_path(path):
 if path in PATHS:return True
 match=re.fullmatch(re.escape(RANGE_PREFIX)+r'(\d{10})&end=(\d{10})&step=5',path)
 if not match:return False
 try:return history_path(int(match[1]),int(match[2]))==path
 except ValueError:return False
def command(*args):return [*webhooks.command(),'-f',str(ROOT/'compose.monitoring.yaml'),*args]
def compose(*args):return identity.run(command(*args))
def secret_dir():
 path=ROOT/'secrets/monitoring'
 if path.resolve()!=path.absolute():raise ValueError('Linked credential directory refused')
 return path
def validate_secrets():
 folder=secret_dir();names=('admin-password','signing-key')
 if not folder.is_dir() or {p.name for p in folder.iterdir()}!=set(names):raise ValueError('Missing or partial credential state preserved')
 for name in names:
  p=folder/name
  if p.resolve()!=p.absolute() or not p.is_file() or p.stat().st_size!=64 or not re.fullmatch('[0-9a-f]{64}',p.read_text(encoding='ascii')):raise ValueError('Invalid credential state preserved')
def grafana_volume_exists():return bool(docker.docker('volume','ls','--filter','name=^project-resolve_grafana-data$','--format','{{.Name}}').strip())
def setup():
 folder=secret_dir();names=('admin-password','signing-key')
 if folder.exists():validate_secrets();return
 if grafana_volume_exists():raise ValueError('Existing Grafana data requires preserved credentials')
 if os.name=='nt' and __import__('sys').version_info<(3,12,4):raise ValueError('Protected mkdir requires Python3.12.4')
 folder.parent.mkdir(exist_ok=True);folder.mkdir(mode=0o700)
 for name in names:
  p=folder/name
  with p.open('x',encoding='ascii') as out:out.write(secrets.token_hex(32))
  os.chmod(p,0o600)
def validate_volume(value,name):
 labels=value.get('Labels') or {}
 if labels.get('com.docker.compose.project')!='project-resolve' or labels.get('com.docker.compose.volume')!=name:raise ValueError('Unowned monitoring volume')
def service(name,required=False):
 ids=docker.docker('ps','-a','--filter','name=^/project-resolve-'+name+'-1$','--format','{{.ID}}').decode().splitlines()
 if not ids and not required:return None
 if len(ids)!=1:raise ValueError('Expected single project service')
 value=json.loads(docker.docker('inspect',ids[0]))[0];labels=value['Config'].get('Labels') or {}
 if labels.get('com.docker.compose.project')!='project-resolve' or labels.get('com.docker.compose.service')!=name:raise ValueError('Unowned service')
 return value
def validate_runtime(value,name,running=True):
 expected=PROMETHEUS_IMAGE if name=='prometheus' else GRAFANA_IMAGE
 ports={} if name=='prometheus' else {'3000/tcp':[{'HostIp':'127.0.0.1','HostPort':'3001'}]}
 networks={'project-resolve_telemetry'}|({'project-resolve_monitoring-edge'} if name=='grafana' else set())
 actual=set(value['NetworkSettings']['Networks'])
 # Allow the initial internal-only Grafana configuration only during guarded migration.
 migrating=not running and name=='grafana' and actual=={'project-resolve_telemetry'}
 if (running and not value['State']['Running']) or value['Config']['Image']!=expected or (value['HostConfig'].get('PortBindings') or {})!=ports or (actual!=networks and not migrating):raise ValueError('Monitoring runtime differs')
 effective={k:v for k,v in value['NetworkSettings'].get('Ports',{}).items() if v}
 if running and effective!=ports:raise ValueError('Effective port publication differs')
def validate_api(current,desired):
 env=dict(x.split('=',1) for x in current['Config']['Env'])
 if env.get('RESOLVE_AUTH_MODE')!='oidc' or env.get('RESOLVE_BOOTSTRAP_ENABLED')!='false':raise ValueError('Unsupported live API identity mode')
 if any(env.get(k)!=str(v) for k,v in desired['environment'].items()):raise ValueError('Composed API environment differs; preserved')
 actual=set(current['NetworkSettings']['Networks']);expected={'project-resolve_'+x for x in desired['networks']}
 if actual not in (expected,expected-{'project-resolve_telemetry'}):raise ValueError('Composed API networks differ; preserved')
def guard(required=False):
 if selection.read_mode()!='oidc':raise ValueError('Monitoring requires retained OIDC deployment')
 api=service('api',True)
 configured=json.loads(compose('config','--format','json'))['services']['api'];validate_api(api,configured)
 for name in ('prometheus-data','grafana-data'):
  ids=docker.docker('volume','ls','--filter','name=^project-resolve_'+name+'$','--format','{{.Name}}').decode().splitlines()
  if len(ids)>1:raise ValueError('Unexpected volume count')
  if ids:validate_volume(json.loads(docker.docker('volume','inspect',ids[0]))[0],name)
 for name,internal,services in [('telemetry',True,('api','prometheus','grafana')),('monitoring-edge',False,('grafana',))]:
  ids=docker.docker('network','ls','--filter','name=^project-resolve_'+name+'$','--format','{{.ID}}').decode().splitlines()
  if len(ids)>1:raise ValueError('Unexpected network count')
  if ids:
   network=json.loads(docker.docker('network','inspect',ids[0]))[0];labels=network.get('Labels') or {}
   if network.get('Internal') is not internal or labels.get('com.docker.compose.project')!='project-resolve' or labels.get('com.docker.compose.network')!=name:raise ValueError('Unowned monitoring network')
   for cid in network.get('Containers',{}):
    labels=json.loads(docker.docker('inspect',cid))[0]['Config'].get('Labels') or {}
    if labels.get('com.docker.compose.project')!='project-resolve' or labels.get('com.docker.compose.service') not in services:raise ValueError('Unexpected telemetry participant')
 for name in ('prometheus','grafana'):
  value=service(name,required)
  if value:validate_runtime(value,name,required)
 grafana=service('grafana',required)
 if grafana and grafana['State']['Running'] and grafana['NetworkSettings'].get('Ports',{}).get('3000/tcp')==[{'HostIp':'127.0.0.1','HostPort':'3001'}]:return
 with socket.socket() as probe:probe.bind(('127.0.0.1',3001))
def request(path,authenticated=True):
 if not allowed_path(path):raise ValueError('Unapproved operator request')
 guard(required=True)
 context=ssl.create_default_context(cafile=str(ROOT/'certs/resolve/ca.crt'))
 headers={}
 if authenticated:
  validate_secrets();password=(secret_dir()/'admin-password').read_text(encoding='ascii')
  headers['Authorization']='Basic '+base64.b64encode(('resolve-operator:'+password).encode()).decode()
 conn=http.client.HTTPSConnection('localhost',3001,context=context,timeout=5)
 try:
  conn.request('GET',path,headers=headers);response=conn.getresponse();raw=response.read(1024*1024+1)
  if len(raw)>1024*1024 or 300<=response.status<400:raise ValueError('Oversized or redirected response')
  return response.status,json.loads(raw)
 finally:conn.close()
def verify():
 guard(required=True);status,health=request('/api/health',False)
 if status!=200 or health.get('database')!='ok':raise ValueError('Grafana unhealthy')
 status,_=request('/api/dashboards/uid/resolve-overview',False)
 if status!=401:raise ValueError('Anonymous dashboard access not denied')
 status,dashboard=request('/api/dashboards/uid/resolve-overview')
 if status!=200 or dashboard['dashboard']['uid']!='resolve-overview':raise ValueError('Dashboard missing')
 status,metric=request(PATHS[2])
 if status!=200 or metric.get('status')!='success' or len(metric['data']['result'])!=1 or metric['data']['result'][0]['value'][1]!='1':raise ValueError('API scrape not healthy')
 return {'grafana_https_ready':True,'anonymous_dashboard_status':401,'provisioned_dashboard':True,'api_scrape_up':1,'external_notifications':False}
def start():
 guard();setup();compose('config','--quiet')
 compose('--dry-run','pull','prometheus','grafana');compose('pull','prometheus','grafana')
 compose('run','--rm','--no-deps','--entrypoint','/bin/promtool','prometheus','check','config','/etc/prometheus/prometheus.yml')
 compose('--dry-run','up','-d','--no-deps','--no-build','api','prometheus','grafana')
 compose('up','-d','--no-deps','--no-build','api','prometheus','grafana')
 compose('--dry-run','restart','web');compose('restart','web')
 for attempt in range(30):
  try:return verify()
  except (OSError,ValueError,http.client.HTTPException):
   if attempt==29:raise
   time.sleep(2)
def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['setup','start','verify']);g=parser.add_mutually_exclusive_group();g.add_argument('--run',action='store_true');g.add_argument('--dry-run',action='store_true');args=parser.parse_args(argv)
 if not args.run:print(json.dumps({'dry_run':True,'action':args.action,'project':'project-resolve','grafana_origin':'https://localhost:3001','prometheus_public_ports':[]}));return 0
 try:
  result=setup() if args.action=='setup' else start() if args.action=='start' else verify();print(json.dumps(result or {'credentials_preserved_or_created':True}));return 0
 except Exception:print(json.dumps({'ok':False,'error':'monitoring_operation_failed','details_withheld':True}));return 1
if __name__=='__main__':raise SystemExit(main())
