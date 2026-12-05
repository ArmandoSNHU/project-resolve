"""Fixed local gateway DNS/TCP/TLS/HTTP diagnostics. Read-only, dry-run by default."""
import argparse
from datetime import datetime,timezone
import hashlib
import http.client
import ipaddress
import json
import os
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
TARGETS={'compose':8443,'kubernetes':9443}
LAYERS=('dns','tcp','tls','http')

def stamp():return datetime.now(timezone.utc).isoformat()

def document(target):
 if target not in TARGETS:raise ValueError('Invalid target')
 return {'schema_version':1,'checked_at':stamp(),'vantage':'host-loopback','target':target,'origin':f'https://localhost:{TARGETS[target]}','path':'/health/ready','trust':'project-ca','dry_run':False,'ok':False,'checks':[]}

def tls_context():
 ca=ROOT/'certs/resolve/ca.crt'
 if ca.resolve()!=ca.absolute() or not ca.is_file() or ca.stat().st_size>65536:raise ValueError('Project CA unavailable')
 # Unlike create_default_context, this does not honor SSLKEYLOGFILE.
 context=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
 context.minimum_version=ssl.TLSVersion.TLSv1_2
 context.verify_mode=ssl.CERT_REQUIRED;context.check_hostname=True
 context.load_verify_locations(cafile=str(ca))
 return context

class ProbeFailure(Exception):
 def __init__(self,code):self.code=code

def probe(target):
 result=document(target);port=TARGETS[target];overall=time.monotonic();connection=None;response=None
 try:
  for layer in LAYERS:
   started=time.monotonic();item={'layer':layer,'checked_at':stamp(),'status':'pass'}
   try:
    if layer=='dns':
     answers=socket.getaddrinfo('localhost',port,type=socket.SOCK_STREAM)
     addresses={entry[4][0] for entry in answers}
     if not addresses or len(addresses)>8:raise ProbeFailure('invalid_dns_answer')
     if any(not ipaddress.ip_address(address).is_loopback for address in addresses):raise ProbeFailure('unsafe_dns_answer')
     if '127.0.0.1' not in addresses:raise ProbeFailure('ipv4_loopback_missing')
     item.update(code='resolved',addresses=sorted(addresses))
    elif layer=='tcp':
     connection=socket.socket(socket.AF_INET,socket.SOCK_STREAM);connection.settimeout(3)
     connection.connect(('127.0.0.1',port));item.update(code='connected',address='127.0.0.1',port=port)
    elif layer=='tls':
     try:context=tls_context()
     except ssl.SSLCertVerificationError:raise
     except (OSError,ValueError):raise ProbeFailure('ca_unavailable') from None
     connection=context.wrap_socket(connection,server_hostname='localhost')
     certificate=connection.getpeercert()
     item.update(code='verified',protocol=connection.version(),certificate_sha256=hashlib.sha256(connection.getpeercert(binary_form=True)).hexdigest(),not_after=certificate.get('notAfter'))
    else:
     connection.sendall(f'GET /health/ready HTTP/1.1\r\nHost: localhost:{port}\r\nConnection: close\r\nAccept: application/json\r\n\r\n'.encode('ascii'))
     response=http.client.HTTPResponse(connection);response.begin();status=response.status
     item['http_status']=status
     if 300<=status<400:raise ProbeFailure('redirect_refused')
     if status!=200:raise ProbeFailure('http_unhealthy')
     item['code']='ready'
   except ProbeFailure as error:item.update(status='fail',code=error.code)
   except socket.gaierror:item.update(status='fail',code='resolution_failed')
   except ssl.SSLCertVerificationError:item.update(status='fail',code='certificate_invalid')
   except TimeoutError:item.update(status='fail',code='timeout')
   except ConnectionRefusedError:item.update(status='fail',code='connection_refused')
   except ssl.SSLError:item.update(status='fail',code='tls_failed')
   except http.client.HTTPException:item.update(status='fail',code='http_protocol_error')
   except (OSError,ValueError):item.update(status='fail',code=layer+'_failed')
   item['elapsed_ms']=round((time.monotonic()-started)*1000,3);result['checks'].append(item)
   if item['status']=='fail':
    result['checks'].extend({'layer':remaining,'status':'skipped','code':'previous_layer_failed'} for remaining in LAYERS[len(result['checks']):]);break
  result['ok']=all(item['status']=='pass' for item in result['checks'])
 finally:
  if response is not None:response.close()
  if connection is not None:connection.close()
 result['elapsed_ms']=round((time.monotonic()-overall)*1000,3)
 return result

def run_bounded(target):
 result=document(target);started=time.monotonic()
 environment={key:value for key,value in os.environ.items() if key.upper() in ('SYSTEMROOT','WINDIR','PATH','TEMP','TMP','LANG','LC_ALL')}
 code="import runpy,sys,json; module=runpy.run_path(sys.argv[1]); print(json.dumps(module['probe'](sys.argv[2])))"
 try:
  worker=subprocess.run([sys.executable,'-I','-c',code,str(Path(__file__).resolve()),target],capture_output=True,timeout=20,env=environment,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
  if worker.returncode or len(worker.stdout)>16384:raise ValueError('Worker failed')
  value=json.loads(worker.stdout)
  if not isinstance(value,dict) or value.get('target')!=target or type(value.get('ok')) is not bool or not isinstance(value.get('checks'),list) or len(value['checks'])!=4:raise ValueError('Invalid result')
  return value
 except subprocess.TimeoutExpired:result['error']='deadline_exceeded'
 except (OSError,ValueError):result['error']='probe_unavailable'
 result['checks']=[{'layer':layer,'status':'unknown','code':result['error']} for layer in LAYERS]
 result['elapsed_ms']=round((time.monotonic()-started)*1000,3);return result

class Parser(argparse.ArgumentParser):
 def error(self,message):raise ValueError('Invalid arguments')

def main(argv=None):
 parser=Parser(description=__doc__);parser.add_argument('--target',choices=tuple(TARGETS),default='compose')
 group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true')
 try:args=parser.parse_args(argv)
 except ValueError:print(json.dumps({'schema_version':1,'error':'invalid_arguments'}));return 2
 if not args.run:
  result=document(args.target);result.update(dry_run=True,network_accessed=False,checks=list(LAYERS));print(json.dumps(result));return 0
 result=run_bounded(args.target);print(json.dumps(result));return 0 if result['ok'] else 1

if __name__=='__main__':raise SystemExit(main())
