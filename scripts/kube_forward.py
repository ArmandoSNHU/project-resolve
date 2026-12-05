"""Owned loopback-only Kubernetes browser access. No host network changes."""
import argparse
import http.client
import json
import os
import socket
import ssl
import subprocess
import time
import uuid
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

def available():
    with socket.socket() as probe:probe.bind(('127.0.0.1',9443))

def running(pid):
    if type(pid) is not int or pid<=0 or os.name!='nt':raise ValueError('Invalid Windows process identity')
    import ctypes
    from ctypes import wintypes
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];kernel.OpenProcess.restype=wintypes.HANDLE
    kernel.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    handle=kernel.OpenProcess(0x1000,False,pid)
    if not handle:
        if ctypes.get_last_error()==87:return False
        raise ValueError('Process identity unavailable')
    try:
        code=wintypes.DWORD()
        if not kernel.GetExitCodeProcess(handle,ctypes.byref(code)):raise ValueError('Process state unavailable')
        return code.value==259
    finally:kernel.CloseHandle(handle)

def process_image(pid):
    if type(pid) is not int or pid<=0 or os.name!='nt':raise ValueError('Invalid Windows process identity')
    import ctypes
    from ctypes import wintypes
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];kernel.OpenProcess.restype=wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes=[wintypes.HANDLE,wintypes.DWORD,wintypes.LPWSTR,ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    handle=kernel.OpenProcess(0x1000,False,pid)
    if not handle:
        if ctypes.get_last_error()==87:return None
        raise ValueError('Process image unavailable; retained record preserved')
    try:
        size=wintypes.DWORD(32768);buffer=ctypes.create_unicode_buffer(size.value)
        if not kernel.QueryFullProcessImageNameW(handle,0,buffer,ctypes.byref(size)):raise ValueError('Process image unavailable; retained record preserved')
        return buffer.value
    finally:kernel.CloseHandle(handle)

def forward_running(record):
    if not running(record.get('pid')):return False
    image=process_image(record['pid'])
    # A reused PID belonging to a different executable is not our forward.
    # Same executable or unavailable identity stays conservative: never kill it.
    return image is not None and os.path.normcase(os.path.abspath(image))==os.path.normcase(os.path.abspath(command()[0]))

def recover():
    kube_app.guard();path=kube_seed.file('forward.json')
    record=json.loads(path.read_text())
    if record.get('command')!=command():raise ValueError('Unrecognized forward record')
    if forward_running(record):
        try:return verify()
        except (OSError,ValueError):pass
        # A request makes kubectl notice a replaced destination pod and exit.
        for _ in range(10):
            if not forward_running(record):break
            time.sleep(0.2)
        if forward_running(record):raise ValueError('Recorded process still running; preserved')
    available();suffix=uuid.uuid4().hex
    path.rename(kube_seed.file('forward-'+suffix+'.json'))
    log=kube_seed.file('forward.log')
    if log.exists():log.rename(kube_seed.file('forward-'+suffix+'.log'))
    return start()


def start():
    kube_app.guard();record=kube_app.state()
    current=json.loads(kube.raw_kubectl('get','service','web','-o','json'))
    if current['metadata']['uid']!=record['resources'].get('Service/web') or current['spec']['type']!='ClusterIP':raise ValueError('Unowned gateway service')
    path=kube_seed.file('forward.json')
    if path.exists():raise ValueError('Existing forward record preserved; use verify or inspect owned process')
    available()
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
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['start','verify','recover'],default='start',nargs='?')
    group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true')
    args=parser.parse_args(argv)
    if not args.run:print(json.dumps({'dry_run':True,'action':args.action,'bind':'127.0.0.1:9443','host_configuration_changed':False}));return 0
    try:print(json.dumps({'start':start,'verify':verify,'recover':recover}[args.action]()));return 0
    except Exception:
        print('Kubernetes forward failed; raw output withheld; existing records preserved.');return 1

if __name__=='__main__':raise SystemExit(main())
