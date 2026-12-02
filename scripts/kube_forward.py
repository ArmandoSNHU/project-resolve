"""Owned loopback-only Kubernetes browser access. No host network changes."""
import argparse
import http.client
import json
import os
import socket
import ssl
import subprocess
import time
import kube_app
import kube
import kube_seed
import kube_tools
import tls

def command():
    return [str(kube_tools.binary('kubectl')),'--kubeconfig='+str(kube.kubeconfig()),'--context='+kube.CONTEXT,
            '--namespace='+kube.NAME,'port-forward','--address=127.0.0.1','service/web','9443:8443']

def verify():
    conn=http.client.HTTPSConnection('localhost',9443,timeout=5,context=ssl.create_default_context())
    try:
        conn.request('GET','/health/ready');response=conn.getresponse();value=json.loads(response.read(65536))
        if response.status!=200:raise ValueError('Gateway not ready')
        return {'trusted_gateway_ready':True,'origin':'https://localhost:9443'}
    finally:conn.close()

def start():
    kube_app.guard();record=kube_app.state()
    current=json.loads(kube.raw_kubectl('get','service','web','-o','json'))
    if current['metadata']['uid']!=record['resources'].get('Service/web') or current['spec']['type']!='ClusterIP':raise ValueError('Unowned gateway service')
    path=kube_seed.file('forward.json')
    if path.exists():raise ValueError('Existing forward record preserved; use verify or inspect owned process')
    with socket.socket() as probe:probe.bind(('127.0.0.1',9443))
    kube_tools.verify()
    log=kube_seed.file('forward.log')
    with log.open('xb') as output:
        process=subprocess.Popen(command(),cwd=kube.ROOT,env=kube_tools.environment(),stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,
                                 creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    with path.open('x',encoding='utf-8') as output:json.dump({'pid':process.pid,'command':command(),'service_uid':current['metadata']['uid']},output)
    os.chmod(path,0o600)
    for _ in range(20):
        if process.poll() is not None:raise ValueError('Forward exited; retained process record')
        try:return verify()
        except (OSError,ValueError):time.sleep(1)
    process.terminate();process.wait(timeout=10)
    raise ValueError('Gateway unavailable; owned new forward stopped, record retained')

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['start','verify'],default='start',nargs='?')
    group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true')
    args=parser.parse_args(argv)
    if not args.run:print(json.dumps({'dry_run':True,'action':args.action,'bind':'127.0.0.1:9443','host_configuration_changed':False}));return 0
    try:print(json.dumps(start() if args.action=='start' else verify()));return 0
    except Exception:
        print('Kubernetes forward failed; raw output withheld; existing records preserved.');return 1

if __name__=='__main__':raise SystemExit(main())
