"""Pinned project-local Kubernetes tooling. Dry-run by default; no global installation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import urllib.request
import identity

ROOT=Path(__file__).resolve().parents[1]


def pins():return json.loads((ROOT/'infra/kubernetes/versions.json').read_text())


def binary(name):
    if name not in ('kind','kubectl'):raise ValueError('Unknown tool')
    path=ROOT/'artifacts/kubernetes/bin'/(name+'.exe')
    if path.resolve()!=path.absolute():raise ValueError('Linked tool path refused')
    return path


def download(url):
    if not url.startswith('https://'):raise ValueError('HTTPS tool source required')
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(url,timeout=180) as response:
        value=response.read(256*1024*1024+1)
    if len(value)>256*1024*1024:raise ValueError('Tool download exceeds bound')
    return value


def install_one(name,pin):
    path=binary(name)
    if path.exists():
        if hashlib.sha256(path.read_bytes()).hexdigest()!=pin['sha256']:raise ValueError('Unexpected existing tool preserved')
        return
    value=download(pin['url'])
    if hashlib.sha256(value).hexdigest()!=pin['sha256']:raise ValueError('Tool checksum differs; not installed')
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as output:output.write(value)


def install():
    if os.name!='nt':raise ValueError('Pinned tool set is Windows amd64 only')
    for name in ('kind','kubectl'):install_one(name,pins()[name])


def environment():
    env={key:value for key,value in identity.environment().items() if not key.upper().startswith(('KUBE','KIND_'))}
    env['DOCKER_HOST']='npipe:////./pipe/docker_engine'
    env['KUBECONFIG']=str(ROOT/'secrets/kubernetes/kubeconfig')
    env['KIND_EXPERIMENTAL_PROVIDER']='docker'
    env['KIND_EXPERIMENTAL_DOCKER_NETWORK']='project-resolve-kubernetes'
    return env


def execute_result(name,*args,timeout=30):
    path=binary(name)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=pins()[name]['sha256']:raise ValueError('Tool checksum differs')
    return subprocess.run([str(path),*args],cwd=ROOT,env=environment(),capture_output=True,timeout=timeout)

def execute(name,*args,timeout=30):
    result=execute_result(name,*args,timeout=timeout)
    if result.returncode:raise ValueError('Local tool failed; raw output withheld')
    return result.stdout


def verify():
    expected=pins()
    kind=execute('kind','version').decode().strip()
    client=json.loads(execute('kubectl','version','--client','-o','json'))['clientVersion']['gitVersion']
    if not kind.startswith('kind v'+expected['kind']['version']+' ') or client!='v'+expected['kubectl']['version']:raise ValueError('Executable version differs')
    return {'tool_checksums_verified':True,'kind':expected['kind']['version'],'kubectl':expected['kubectl']['version'],'project_local':True,'cluster_action_performed':False}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',nargs='?',default='install',choices=['install','verify'])
    group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true');args=parser.parse_args(argv)
    if not args.run:print(json.dumps({'dry_run':True,'action':args.action,'project_local':True,'global_path_changed':False,'cluster_action_performed':False}));return 0
    try:
        if args.action=='install':install()
        print(json.dumps(verify()));return 0
    except Exception:
        print('Kubernetes tool operation failed; existing files preserved; raw output withheld.');return 1


if __name__=='__main__':raise SystemExit(main())
