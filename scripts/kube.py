"""Owned local kind cluster only. Dry-run default; no delete or arbitrary kubectl command."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import identity
import kube_tools

ROOT=Path(__file__).resolve().parents[1]
NAME='project-resolve'
CONTEXT='kind-project-resolve'
NETWORK='project-resolve-kubernetes'
SERVER='https://127.0.0.1:16443'


def directory():
    path=ROOT/'secrets/kubernetes'
    if path.resolve()!=path.absolute():raise ValueError('Linked Kubernetes directory refused')
    return path


def kubeconfig():
    path=directory()/'kubeconfig'
    if path.resolve()!=path.absolute():raise ValueError('Linked kubeconfig refused')
    return path


def save(value):
    path=directory()/'ownership.json';pending=directory()/'ownership.pending'
    if path.resolve()!=path.absolute():raise ValueError('Linked ownership file refused')
    with pending.open('x',encoding='ascii') as output:json.dump(value,output)
    os.chmod(pending,0o600);pending.replace(path)


def owned():
    path=directory()/'ownership.json'
    if path.resolve()!=path.absolute():raise ValueError('Linked ownership file refused')
    value=json.loads(path.read_text())
    if value.get('version')!=1 or value.get('cluster')!=NAME or value.get('server')!=SERVER or value.get('image')!=kube_tools.pins()['node']['image'] or value.get('phase') not in ('creating','ready'):raise ValueError('Unrecognized ownership state')
    return value


def docker(*args,timeout=300):
    result=subprocess.run(['docker','--host','npipe:////./pipe/docker_engine',*args],cwd=ROOT,env=kube_tools.environment(),capture_output=True,timeout=timeout)
    if result.returncode:raise ValueError('Project Docker operation failed; raw output withheld')
    return result.stdout


def validate_config(value):
    try:
        if value.get('kind')!='Config' or value.get('apiVersion')!='v1' or value.get('current-context')!=CONTEXT or value.get('extensions') or value.get('preferences'):raise ValueError('Unexpected kubeconfig context')
        if any(len(value[key])!=1 or value[key][0]['name']!=CONTEXT for key in ('clusters','users','contexts')):raise ValueError('Unexpected kubeconfig objects')
        cluster=value['clusters'][0]['cluster'];user=value['users'][0]['user'];context=value['contexts'][0]['context']
        if set(cluster)!={'server','certificate-authority-data'} or cluster['server']!=SERVER:raise ValueError('Unexpected API endpoint or transport')
        if set(user)!={'client-certificate-data','client-key-data'}:raise ValueError('External credentials/plugins refused')
        if set(context)-{'cluster','user','namespace'} or context.get('cluster')!=CONTEXT or context.get('user')!=CONTEXT or context.get('namespace',NAME)!=NAME:raise ValueError('Unexpected context binding')
        ca=base64.b64decode(cluster['certificate-authority-data'],validate=True)
        if not ca or any(not base64.b64decode(user[key],validate=True) for key in user):raise ValueError('Empty credentials')
        return hashlib.sha256(ca.strip()).hexdigest()
    except (KeyError,TypeError):raise ValueError('Malformed private kubeconfig') from None


def validate_node(node,state):
    try:
        labels=node['Config']['Labels'];bindings=node['HostConfig']['PortBindings']
        if node['Id']!=state['node_id'] or node['Image']!=state['image_id'] or node['Name']!='/'+NAME+'-control-plane' or not node['State']['Running']:raise ValueError('Wrong or stopped node')
        if labels.get('io.x-k8s.kind.cluster')!=NAME or labels.get('io.x-k8s.kind.role')!='control-plane':raise ValueError('Wrong kind ownership labels')
        if bindings!={'6443/tcp':[{'HostIp':'127.0.0.1','HostPort':'16443'}]}:raise ValueError('Unexpected published ports')
        if set(node['NetworkSettings']['Networks'])!={NETWORK}:raise ValueError('Unexpected node network')
    except (KeyError,TypeError):raise ValueError('Malformed node identity') from None


def node_ids():return docker('ps','-a','--filter','label=io.x-k8s.kind.cluster='+NAME,'--format','{{.ID}}').decode().splitlines()


def inspect_node():return json.loads(docker('inspect',NAME+'-control-plane'))[0]


def network_check(state):
    network=json.loads(docker('network','inspect',NETWORK))[0]
    if network['Id']!=state['network_id'] or network.get('Labels',{}).get('io.project-resolve.owner')!='k0':raise ValueError('Unowned Docker network')


def raw_kubectl(*args,timeout=30):
    return kube_tools.execute('kubectl','--kubeconfig',str(kubeconfig()),'--context',CONTEXT,'--namespace',NAME,'--request-timeout=10s',*args,timeout=timeout)


def guard(check_uid=True):
    state=owned();network_check(state);node=inspect_node();validate_node(node,state)
    if kubeconfig().stat().st_size>65536:raise ValueError('Oversize kubeconfig')
    config=json.loads(raw_kubectl('config','view','--raw','-o','json'))
    digest=validate_config(config)
    ca=docker('exec',state['node_id'],'cat','/etc/kubernetes/pki/ca.crt').strip()
    if digest!=hashlib.sha256(ca).hexdigest() or state.get('ca_sha256') not in (None,digest):raise ValueError('Cluster CA differs')
    if check_uid:
        namespace=json.loads(raw_kubectl('get','namespace','kube-system','-o','json'))
        if namespace['metadata']['uid']!=state.get('system_uid'):raise ValueError('Cluster identity differs')
    return state,digest


def kubectl(*args,timeout=30):
    guard();return raw_kubectl(*args,timeout=timeout)


def config_check():
    config=json.loads((ROOT/'infra/kubernetes/kind.json').read_text())
    expected={'kind':'Cluster','apiVersion':'kind.x-k8s.io/v1alpha4','name':NAME,'networking':{'apiServerAddress':'127.0.0.1','apiServerPort':16443,'ipFamily':'ipv4'},'nodes':[{'role':'control-plane'}]}
    if config!=expected:raise ValueError('Unexpected kind configuration')


def available_port():
    with socket.socket() as listener:listener.bind(('127.0.0.1',16443))


def namespace_manifest():
    labels={'app.kubernetes.io/part-of':NAME}
    for mode in ('enforce','warn','audit'):
        labels['pod-security.kubernetes.io/'+mode]='restricted'
        labels['pod-security.kubernetes.io/'+mode+'-version']='v1.37'
    return {'apiVersion':'v1','kind':'Namespace','metadata':{'name':NAME,'labels':labels}}

def validate_namespace_current(current,state):
    saved=state.get('namespace_uid')
    if current is None:
        if saved:raise ValueError('Recorded namespace missing; recovery required')
    elif not saved or current['metadata'].get('uid')!=saved or current['metadata'].get('labels',{}).get('app.kubernetes.io/part-of')!=NAME:
        raise ValueError('Unowned namespace')

def namespace_request(*args):
    result=kube_tools.execute_result('kubectl','--kubeconfig',str(kubeconfig()),'--context',CONTEXT,'--namespace',NAME,'--request-timeout=10s',*args)
    if result.returncode or result.stderr.strip():raise ValueError('Namespace update rejected or produced warnings; inspect existing pod policy')
    return result.stdout

def namespace():
    manifest=ROOT/'infra/kubernetes/namespace.json';value=json.loads(manifest.read_text())
    expected=namespace_manifest()
    if value!=expected:raise ValueError('Unexpected namespace manifest')
    existing=kubectl('get','namespace',NAME,'--ignore-not-found=true','-o','json')
    state=owned()
    current=json.loads(existing) if existing else None
    validate_namespace_current(current,state)
    if current:
        labels={**current['metadata'].get('labels',{}),**expected['metadata']['labels']}
        patch=[{'op':'test','path':'/metadata/uid','value':state['namespace_uid']},{'op':'test','path':'/metadata/resourceVersion','value':current['metadata']['resourceVersion']},{'op':'add','path':'/metadata/labels','value':labels}]
        args=['patch','namespace',NAME,'--type=json','--patch',json.dumps(patch)]
    else:args=['create','-f',str(manifest)]
    namespace_request(*args,'--dry-run=server','-o','json')
    guard()
    result=json.loads(namespace_request(*args,'-o','json'))
    if not current:state['namespace_uid']=result['metadata']['uid'];save(state)


def record_identity(state,digest,system_uid):
    if state.get('ca_sha256') not in (None,digest) or state.get('system_uid') not in (None,system_uid):raise ValueError('Recorded cluster identity changed; preserved')
    return {**state,'ca_sha256':digest,'system_uid':system_uid}


def create():
    kube_tools.verify();config_check();path=directory()
    if not path.exists():
        if os.name=='nt' and sys.version_info<(3,12,4):raise ValueError('Protected kubeconfig directory requires newer Python')
        if node_ids() or kubeconfig().exists() or docker('network','ls','--filter','name=^'+NETWORK+'$','--format','{{.ID}}').strip():raise ValueError('Existing cluster resources refused')
        available_port();path.parent.mkdir(exist_ok=True);path.mkdir(mode=0o700)
        save({'version':1,'cluster':NAME,'server':SERVER,'image':kube_tools.pins()['node']['image'],'phase':'creating'})
    state=owned()
    if state['phase']=='ready':return verify()
    if 'network_id' not in state:
        if docker('network','ls','--filter','name=^'+NETWORK+'$','--format','{{.ID}}').strip():raise ValueError('Existing network without recorded ownership')
        state['network_id']=docker('network','create','--driver','bridge','--label','io.project-resolve.owner=k0',NETWORK).decode().strip();save(state)
    network_check(state)
    if 'image_id' not in state:
        print(json.dumps({'stage':'pulling_pinned_kind_node','cluster':NAME}),flush=True)
        docker('pull',state['image'],timeout=900)
        state['image_id']=json.loads(docker('image','inspect',state['image']))[0]['Id'];save(state)
    if 'node_id' not in state:
        if node_ids() or kubeconfig().exists():raise ValueError('Partial resources need explicit ownership review')
        available_port()
        print(json.dumps({'stage':'creating_owned_kind_cluster','cluster':NAME}),flush=True)
        try:
            kube_tools.execute('kind','create','cluster','--name',NAME,'--config',str(ROOT/'infra/kubernetes/kind.json'),'--image',state['image'],'--kubeconfig',str(kubeconfig()),'--retain','--wait','180s',timeout=600)
        finally:
            if node_ids():
                state['node_id']=inspect_node()['Id'];save(state)
    node=inspect_node();validate_node(node,state)
    if not kubeconfig().exists():
        value=kube_tools.execute('kind','get','kubeconfig','--name',NAME)
        with kubeconfig().open('xb') as output:output.write(value)
    os.chmod(kubeconfig(),0o600)
    docker('update','--memory','8g','--memory-swap','8g','--cpus','4','--pids-limit','4096',state['node_id'])
    _,digest=guard(False)
    state=record_identity(state,digest,json.loads(raw_kubectl('get','namespace','kube-system','-o','json'))['metadata']['uid']);save(state)
    namespace();result=verify();state=owned();state['phase']='ready';save(state)
    return result


def verify():
    state,_=guard()
    kubectl('wait','--for=condition=Ready','nodes','--all','--timeout=180s',timeout=210)
    deadline=time.monotonic()+180
    while True:
        pods=json.loads(kubectl('get','pods','--all-namespaces','-o','json'))['items']
        active=[pod for pod in pods if pod.get('status',{}).get('phase')!='Succeeded']
        if active and all(any(c.get('type')=='Ready' and c.get('status')=='True' for c in pod.get('status',{}).get('conditions',[])) for pod in active):break
        if time.monotonic()>deadline:raise ValueError('System pods not ready')
        time.sleep(2)
    current=json.loads(kubectl('get','namespace',NAME,'-o','json'))
    if current['metadata']['uid']!=state.get('namespace_uid'):raise ValueError('Project namespace identity differs')
    node=inspect_node();limits=node['HostConfig']
    if limits['Memory']!=8589934592 or limits['NanoCpus']!=4000000000 or limits['PidsLimit']!=4096:raise ValueError('Node resource limits differ')
    nodes=json.loads(kubectl('get','nodes','-o','json'))['items']
    if len(nodes)!=1 or nodes[0]['status']['nodeInfo']['kubeletVersion']!='v'+kube_tools.pins()['node']['version']:raise ValueError('Unexpected node version/count')
    return {'cluster':NAME,'ready_nodes':len(nodes),'ready_pods':len(active),'namespace_verified':True,'api_loopback_only':True,'ownership_verified':True,'memory_limit_bytes':limits['Memory'],'cpu_limit':4,'network_policy_enforcement_claimed':False}


def restart():
    state,_=guard();docker('restart',state['node_id'])
    deadline=time.monotonic()+90
    while True:
        try:guard();break
        except ValueError:
            if time.monotonic()>deadline:raise
            time.sleep(2)
    return verify()


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['create','verify','restart'])
    group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true');args=parser.parse_args(argv)
    if not args.run:print(json.dumps({'dry_run':True,'action':args.action,'cluster':NAME,'api_endpoint':SERVER,'default_kubeconfig_changed':False,'delete_supported':False}));return 0
    try:print(json.dumps({'create':create,'verify':verify,'restart':restart}[args.action]()));return 0
    except Exception:
        print('Kubernetes operation failed; existing resources retained; private output withheld. Inspect project ownership state before retry.');return 1


if __name__=='__main__':raise SystemExit(main())
