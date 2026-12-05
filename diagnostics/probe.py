"""Allowlisted internal DNS/TCP/HTTP evidence; no TLS or database-auth claim."""
import argparse,http.client,ipaddress,json,os,socket,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path

TARGETS={'fixture':{'fixture':('diagnostic-target',8091,'/'),'closed':('diagnostic-target',8092,None),'missing':('resolve-missing.invalid',8091,None)},'internal':{'api':('api',8000,'/health/ready'),'postgres':('postgres',5432,None),'redis':('redis',6379,None),'receiver':('webhook-receiver',8090,'/health/ready')}}
def target(profile,name):
 if profile not in TARGETS or name not in TARGETS[profile]:raise ValueError('Unknown target')
 return TARGETS[profile][name]
def stamp():return datetime.now(timezone.utc).isoformat()
def document(profile,name):
 host,port,path=target(profile,name)
 return {'schema_version':1,'checked_at':stamp(),'vantage':'diagnostic-probe:'+profile,'target':name,'host':host,'port':port,'path':path,'tls':'not_applicable','dry_run':False,'ok':False,'checks':[]}
class Failure(Exception):
 def __init__(self,code):self.code=code

def measure(profile,name):
 result=document(profile,name);host,port,path=target(profile,name);layers=['dns','tcp']+(['http'] if path else []);connection=None;response=None;overall=time.monotonic()
 try:
  for layer in layers:
   started=time.monotonic();item={'layer':layer,'checked_at':stamp(),'status':'pass'}
   try:
    if layer=='dns':
     addresses=sorted({x[4][0] for x in socket.getaddrinfo(host,port,family=socket.AF_INET,type=socket.SOCK_STREAM)})
     if not addresses or len(addresses)>8:raise Failure('unsafe_dns_answer')
     for address in addresses:
      ip=ipaddress.ip_address(address)
      if ip.version!=4 or not ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_unspecified:raise Failure('unsafe_dns_answer')
     item.update(code='resolved',addresses=addresses)
    elif layer=='tcp':
     connection=socket.socket(socket.AF_INET,socket.SOCK_STREAM);connection.settimeout(3);connection.connect((addresses[0],port));item['code']='connected'
    else:
     connection.sendall(f'GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nConnection: close\r\n\r\n'.encode('ascii'))
     response=http.client.HTTPResponse(connection);response.begin();item['http_status']=response.status
     if 300<=response.status<400:raise Failure('redirect_refused')
     if response.status!=200:raise Failure('http_unhealthy')
     item['code']='ready'
   except Failure as error:item.update(status='fail',code=error.code)
   except socket.gaierror:item.update(status='fail',code='resolution_failed')
   except TimeoutError:item.update(status='fail',code='timeout')
   except ConnectionRefusedError:item.update(status='fail',code='connection_refused')
   except http.client.HTTPException:item.update(status='fail',code='http_protocol_error')
   except (OSError,ValueError):item.update(status='fail',code=layer+'_failed')
   item['elapsed_ms']=round((time.monotonic()-started)*1000,3);result['checks'].append(item)
   if item['status']=='fail':
    result['checks'].extend({'layer':later,'status':'skipped','code':'previous_layer_failed'} for later in layers[len(result['checks']):]);break
  result['ok']=all(c['status']=='pass' for c in result['checks'])
 finally:
  if response:response.close()
  if connection:connection.close()
 result['elapsed_ms']=round((time.monotonic()-overall)*1000,3);return result

def bounded(profile,name):
 result=document(profile,name);started=time.monotonic()
 code="import runpy,sys,json; m=runpy.run_path(sys.argv[1]); print(json.dumps(m['measure'](sys.argv[2],sys.argv[3])))"
 try:
  run=subprocess.run([sys.executable,'-I','-c',code,str(Path(__file__).resolve()),profile,name],capture_output=True,timeout=20,env={k:v for k,v in os.environ.items() if k.upper() in ('PATH','SYSTEMROOT','WINDIR','TEMP','TMP')})
  if run.returncode or len(run.stdout)>16384:raise ValueError('Worker failed')
  value=json.loads(run.stdout)
  if not isinstance(value,dict) or value.get('target')!=name or type(value.get('ok')) is not bool:raise ValueError('Invalid result')
  return value
 except subprocess.TimeoutExpired:result['error']='deadline_exceeded'
 except (OSError,ValueError):result['error']='probe_unavailable'
 result['elapsed_ms']=round((time.monotonic()-started)*1000,3);return result

class Parser(argparse.ArgumentParser):
 def error(self,message):raise ValueError('Invalid arguments')
def main(argv=None):
 parser=Parser(description=__doc__);parser.add_argument('--target',required=True);group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true')
 try:
  args=parser.parse_args(argv);profile=os.environ.get('RESOLVE_PROBE_PROFILE','fixture');value=document(profile,args.target)
 except ValueError:print(json.dumps({'schema_version':1,'error':'invalid_arguments'}));return 2
 if not args.run:value.update(dry_run=True,network_accessed=False)
 else:value=bounded(profile,args.target)
 print(json.dumps(value));return 0 if not args.run or value['ok'] else 1
if __name__=='__main__':raise SystemExit(main())
