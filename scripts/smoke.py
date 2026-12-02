"""Real local smoke checks. Reads local secrets without displaying them."""
import argparse
import json
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from lab import compose
import auth_mode
import http.client
import ssl
import selection
import oidc_tooling

ROOT = Path(__file__).resolve().parents[1]


def bootstrap_checks(restart):
    if selection.read_mode()=='oidc':raise ValueError('Explicit OIDC credentials required')
    values = dict(line.split('=', 1) for line in (ROOT / '.env').read_text().splitlines() if line and not line.startswith('#'))
    base = f"http://127.0.0.1:{int(values.get('RESOLVE_HTTP_PORT', '8088'))}"

    def request(path, token=None, method='GET', data=None):
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = f'Bearer {token}'
        req = Request(base + path, headers=headers, method=method, data=json.dumps(data).encode() if data is not None else None)
        try:
            with urlopen(req, timeout=12) as response:
                return response.status, json.load(response)
        except HTTPError as exc:
            return exc.code, json.load(exc)

    checks = 0
    assert request('/health/ready')[0] == 200; checks += 1
    assert request('/api/v1/tickets')[0] == 401; checks += 1
    status, ticket = request('/api/v1/tickets', values['NORTHSTAR_TOKEN'], 'POST', {'title': 'Phase 1 persistence smoke check', 'description': 'Created by scripts/smoke.py against real local services.', 'severity': 'S3'})
    assert status == 201; checks += 1
    path = f"/api/v1/tickets/{ticket['id']}"
    assert request(path, values['CEDAR_TOKEN'])[0] == 404; checks += 1
    assert request(path, values['CEDAR_TOKEN'], 'PATCH', {'status': 'resolved'})[0] == 404; checks += 1
    assert request(path, values['NORTHSTAR_TOKEN'], 'PATCH', {'status': 'investigating'})[1]['status'] == 'investigating'; checks += 1
    if restart:
        compose('restart', 'api')
        for _ in range(30):
            try:
                if request('/health/ready')[0] == 200:
                    break
            except (OSError, ValueError):
                pass
            time.sleep(1)
        assert request(path, values['NORTHSTAR_TOKEN'])[1]['status'] == 'investigating'; checks += 1
    assert request(path, values['NORTHSTAR_TOKEN'], 'PATCH', {'status': 'resolved'})[1]['status'] == 'resolved'; checks += 1
    print(f'{checks} live smoke checks passed' + (' (including API restart persistence)' if restart else ''))
    print('Synthetic smoke ticket retained; this is not a completed training exercise')


def restart_api():
    auth_mode.compose('oidc','restart','api')


def oidc_requester():
    context=ssl.create_default_context()
    def request(path,token=None,method='GET',data=None):
        conn=http.client.HTTPSConnection('localhost',8443,context=context,timeout=12)
        headers={'Content-Type':'application/json'}
        if token:headers['Authorization']='Bearer '+token
        try:
            conn.request(method,path,body=json.dumps(data) if data is not None else None,headers=headers)
            response=conn.getresponse();body=response.read(1024*1024)
            if 300<=response.status<400:raise ValueError('Unexpected redirect refused')
            return response.status,json.loads(body)
        finally:conn.close()
    return request


def oidc_checks(request,values,restart):
    north=values['token'];cedar=values['cedar_token'];checks=0
    def require(value):
        nonlocal checks
        if not value:raise ValueError('OIDC smoke assertion failed')
        checks+=1
    status,profile=request('/api/v1/me',north)
    require(status==200 and profile.get('memberships')==[{'tenant_id':'northstar','role':'customer_admin'}])
    status,profile=request('/api/v1/me',cedar)
    require(status==200 and len(profile.get('memberships',[]))==1 and profile['memberships'][0]['tenant_id']=='cedar')
    require(request('/health/ready')[0]==200)
    require(request('/api/v1/tickets')[0]==401)
    status,ticket=request('/api/v1/tickets',north,'POST',{'title':'OIDC persistence smoke check','description':'Synthetic tooling verification; not a completed exercise.','severity':'S3'})
    require(status==201)
    path='/api/v1/tickets/'+ticket['id']
    require(request(path,cedar)[0]==404)
    status,updated=request(path,north,'PATCH',{'status':'investigating'})
    require(status==200 and updated.get('status')=='investigating')
    if restart:
        restart_api()
        for attempt in range(30):
            try:
                if request('/health/ready')[0]==200:break
            except (OSError,ValueError,http.client.HTTPException):pass
            time.sleep(1)
        status,persisted=request(path,north)
        require(status==200 and persisted.get('status')=='investigating')
    status,updated=request(path,north,'PATCH',{'status':'resolved'})
    require(status==200 and updated.get('status')=='resolved')
    return {'checks_passed':checks,'oidc':True,'restart_persistence':restart,'synthetic_ticket_retained':True}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restart',action='store_true')
    parser.add_argument('--oidc',action='store_true')
    group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true')
    args=parser.parse_args(argv)
    if not args.run:
        print(json.dumps({'dry_run':True,'oidc':args.oidc,'restart_api':args.restart,'synthetic_ticket_will_be_retained':True}));return 0
    try:
        if args.oidc:
            if selection.read_mode()!='oidc':raise ValueError('OIDC mode required')
            values=oidc_tooling.consume()
            print(json.dumps(oidc_checks(oidc_requester(),values,args.restart)))
        else:bootstrap_checks(args.restart)
        return 0
    except Exception:
        print('Smoke failed; raw output withheld; no authentication fallback.');return 1
    finally:
        if args.oidc:
            try:oidc_tooling.discard()
            except (OSError,ValueError):
                print('Transient credential cleanup failed; inspect protected handoff.');return 1


if __name__ == '__main__':
    raise SystemExit(main())
