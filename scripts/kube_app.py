"""Guarded ordered K1 deployment. Dry-run default; no delete/adoption or public ports."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import kube
import kube_seed
import kube_tls
import kube_resources as resources

ROOT=Path(__file__).resolve().parents[1]

def guard():
    state,_=kube.guard()
    namespace=json.loads(kube.raw_kubectl('get','namespace',kube.NAME,'-o','json'))
    if namespace['metadata']['uid']!=state.get('namespace_uid'):raise ValueError('Application namespace changed')

def save(state):
    target=kube_seed.file('deployment.json');pending=kube_seed.file('deployment.pending')
    with pending.open('x',encoding='utf-8') as output:json.dump(state,output)
    os.chmod(pending,0o600);pending.replace(target)

def state():
    path=kube_seed.file('deployment.json')
    if not path.exists():return {'version':1,'namespace_uid':kube.owned()['namespace_uid'],'resources':{},'images':{}}
    value=json.loads(path.read_text())
    if value.get('version')!=1 or value.get('namespace_uid')!=kube.owned()['namespace_uid'] or not isinstance(value.get('resources'),dict):raise ValueError('Unrecognized deployment state')
    return value

def secrets():
    bundle=kube_seed.load();db=bundle['database']
    values={'database':{**db,'app-url':'postgresql://resolve_app:'+db['app']+'@postgres:5432/resolve',
       'admin-url':'postgresql://resolve_admin:'+db['admin']+'@postgres:5432/resolve'},
       'realm-seed':{'resolve-realm.json':json.dumps(kube_seed.realm(bundle))},
       'web-tls':{name:(kube_tls.folder()/name).read_text() for name in ('server.crt','server.key')}}
    return [{'apiVersion':'v1','kind':'Secret','metadata':resources.metadata(name),'type':'Opaque','immutable':True,
      'data':{key:base64.b64encode(value.encode()).decode() for key,value in data.items()}} for name,data in values.items()]

def same_secret(desired,current):
    if desired['data']!=current.get('data') or current.get('type')!=desired['type'] or current.get('immutable')!=True:raise ValueError('Existing secret differs; preserved')

def apply(item,record):
    guard();resources.validate(item)
    kind=item['kind'];name=item['metadata']['name'];key=kind+'/'+name
    print('Checking owned resource '+key,flush=True)
    raw=kube.raw_kubectl('get',kind,name,'--ignore-not-found=true','-o','json')
    current=json.loads(raw) if raw else None
    resources.validate_existing(item,current,record['resources'].get(key))
    if current is not None and kind=='Secret':same_secret(item,current);return
    if current is not None and kind=='Job':return
    path=kube_seed.file('operation.json')
    if path.exists():raise ValueError('Prior operation file retained; inspect before retry')
    try:
        with path.open('x',encoding='utf-8') as output:json.dump(item,output)
        os.chmod(path,0o600)
        action='create' if current is None else 'apply'
        extra=[] if current is None else ['--server-side','--field-manager=resolve-k1']
        kube.raw_kubectl(action,*extra,'--dry-run=server','-f',str(path))
        guard()
        result=json.loads(kube.raw_kubectl(action,*extra,'-f',str(path),'-o','json'))
        record['resources'][key]=result['metadata']['uid'];save(record)
    finally:
        if path.exists():path.unlink()

def ensure_image(tag,dockerfile,target,record):
    previous=record['images'].get(tag)
    if previous:
        image=json.loads(kube.docker('image','inspect',tag))[0]['Id']
        if image!=previous:raise ValueError('Recorded image changed')
        return image
    if kube.docker('image','ls','--filter','reference='+tag,'--format','{{.ID}}').strip():raise ValueError('Unrecorded image tag refused')
    kube.docker('build','--file',dockerfile,'--target',target,'--tag',tag,'.',timeout=300)
    return json.loads(kube.docker('image','inspect',tag))[0]['Id']


def build_images(record):
    # Content tags bind local build inputs, not a mutable shared Compose tag.
    for component,directory,dockerfile,target in [('api','backend','backend/Dockerfile','base'),('web','frontend','frontend/Dockerfile','runtime')]:
        paths=[p for p in (ROOT/directory).rglob('*') if p.is_file() and not any(x in p.parts for x in ('node_modules','dist','__pycache__','.pytest_cache'))]
        digest=hashlib.sha256()
        for path in sorted(paths):digest.update(str(path.relative_to(ROOT)).encode());digest.update(path.read_bytes())
        if component=='web':digest.update((ROOT/'infra/nginx.conf').read_bytes())
        tag='resolve-'+component+':k1-'+digest.hexdigest()[:20]
        print('Building local '+component+' image',flush=True)
        guard();image=ensure_image(tag,dockerfile,target,record)
        record['images'][tag]=image;record[component+'_image']=tag;save(record)
        guard();kube.kube_tools.execute('kind','load','docker-image','--name',kube.NAME,tag,timeout=300)
    load_infrastructure()

def load_infrastructure():
    for name,image in resources.IMAGES.items():
        print('Loading pinned '+name+' image',flush=True)
        guard();kube.docker('exec',kube.owned()['node_id'],'crictl','pull',image,timeout=300)


def wait(kind,name):
    guard()
    if kind=='Job':kube.raw_kubectl('wait','--for=condition=complete','job/'+name,'--timeout=300s',timeout=320)
    else:kube.raw_kubectl('rollout','status',kind.lower()+'/'+name,'--timeout=300s',timeout=320)

def render(api_image,web_image):
    expected=resources.manifests(api_image,web_image)+[resources.initializer(api_image),resources.initialization_code()]
    expected_keys={(x['kind'],x['metadata']['name']) for x in expected}
    guard();raw=kube.raw_kubectl('create','--dry-run=client','-k','infra/kubernetes/overlays/local','-o','json')
    if len(raw)>2*1024*1024:raise ValueError('Oversized rendered manifests')
    text=raw.decode();decoder=json.JSONDecoder();items=[]
    while text.strip():
        item,end=decoder.raw_decode(text.lstrip());text=text.lstrip()[end:]
        resources.validate(item)
        if item['kind'] in ('Deployment','StatefulSet','Job'):
            for container in item['spec']['template']['spec']['containers']:
                if container['image']=='resolve-api:k1-local':container['image']=api_image
                elif container['image']=='resolve-web:k1-local':container['image']=web_image
        items.append(item)
    if len(items)!=len(expected) or {(x['kind'],x['metadata']['name']) for x in items}!=expected_keys:raise ValueError('Unexpected rendered resource set')
    return items


def schema_compatible():
    latest=max(int(path.name.split('_',1)[0]) for path in (ROOT/'backend/migrations').glob('[0-9]*_*.sql'))
    if latest!=6:raise ValueError('K1 initializer supports schema6 only; prepare a new versioned migration job before deployment')


def deploy():
    schema_compatible();guard();kube_seed.setup();kube_tls.verify();record=state();save(record)
    build_images(record)
    for item in secrets():apply(item,record)
    items=render(record['api_image'],record['web_image'])
    for item in items:
        if item['kind'] not in ('Deployment','StatefulSet','Job'):apply(item,record)
    pg=next(x for x in items if x['kind']=='StatefulSet');apply(pg,record);wait('StatefulSet','postgres')
    apply(next(x for x in items if x['kind']=='Job'),record);wait('Job','initialize-v1')
    for name in ('redis','keycloak','api','web'):
        item=next(x for x in items if x['kind']=='Deployment' and x['metadata']['name']==name)
        apply(item,record);wait('Deployment',name)
    return {'workloads_ready':True,'resources':len(record['resources']),'public_listener_started':False}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['deploy'])
    group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true')
    args=parser.parse_args(argv)
    if not args.run:print(json.dumps({'dry_run':True,'action':'deploy','namespace':kube.NAME,'ordered':['storage','migration','identity','api','web'],'public_ports':[],'destructive_actions':False}));return 0
    try:print(json.dumps(deploy()));return 0
    except Exception:
        print('Kubernetes deployment failed; retained resources preserved; raw output withheld.');return 1

if __name__=='__main__':raise SystemExit(main())
