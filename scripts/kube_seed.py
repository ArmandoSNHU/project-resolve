"""Separate Kubernetes synthetic identity material. Dry-run default; no cluster changes."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import sys
import uuid

ROOT=Path(__file__).resolve().parents[1]
ORIGIN='https://localhost:9443'
FIXTURES={'northstar-admin':('northstar','customer_admin'),'northstar-member':('northstar','customer_member'),
          'cedar-admin':('cedar','customer_admin'),'cedar-member':('cedar','customer_member'),
          'northstar-support':('northstar','support_engineer'),'lab-instructor':None}

def folder():
    path=ROOT/'secrets/kubernetes/application'
    if path.resolve()!=path.absolute():raise ValueError('Linked application directory refused')
    return path

def file(name):
    path=folder()/name
    if path.resolve()!=path.absolute():raise ValueError('Linked application file refused')
    return path

def subject(username):
    if username not in FIXTURES:raise ValueError('Unknown fixture')
    return str(uuid.uuid5(uuid.NAMESPACE_URL,ORIGIN+'/fixtures/'+username))

def load():
    path=file('bundle.json')
    if not path.is_file() or path.stat().st_size>16384:raise ValueError('Oversized bundle')
    value=json.loads(path.read_text())
    if set(value)!={'version','origin','database','users'} or value['version']!=1 or value['origin']!=ORIGIN:raise ValueError('Unrecognized bundle')
    if set(value['database'])!={'admin','app','identity'} or set(value['users'])!=set(FIXTURES):raise ValueError('Incomplete bundle')
    passwords=list(value['database'].values())+list(value['users'].values())
    if any(not isinstance(x,str) or not re.fullmatch(r'[0-9a-f]{64}',x) for x in passwords) or len(passwords)!=len(set(passwords)):raise ValueError('Invalid credentials')
    return value

def realm(bundle):
    return {'id':'resolve-kubernetes-v1','realm':'resolve','enabled':True,'registrationAllowed':False,
        'resetPasswordAllowed':False,'accessTokenLifespan':120,'revokeRefreshToken':True,
        'refreshTokenMaxReuse':0,'sslRequired':'external',
        'clients':[{'clientId':'resolve-web','enabled':True,'protocol':'openid-connect','publicClient':True,
          'standardFlowEnabled':True,'directAccessGrantsEnabled':False,'implicitFlowEnabled':False,'serviceAccountsEnabled':False,
          'redirectUris':[ORIGIN+'/'],'webOrigins':[ORIGIN],
          'attributes':{'pkce.code.challenge.method':'S256','post.logout.redirect.uris':ORIGIN+'/'},
          'protocolMappers':[{'name':'resolve-api-audience','protocol':'openid-connect','protocolMapper':'oidc-audience-mapper',
            'consentRequired':False,'config':{'included.custom.audience':'resolve-api','id.token.claim':'false','access.token.claim':'true'}}]}],
        'users':[{'id':subject(name),'username':name,'enabled':True,'email':name+'@resolve.invalid',
                  'emailVerified':False,'firstName':'Synthetic','lastName':name,'requiredActions':[],
                  'credentials':[{'type':'password','value':bundle['users'][name],'temporary':False}]} for name in FIXTURES]}

def write(name,value):
    path=file(name)
    with path.open('x',encoding='utf-8') as output:json.dump(value,output,sort_keys=True)
    os.chmod(path,0o600)

def setup():
    path=folder()
    if path.exists():
        bundle=load();seed=file('resolve-realm.json')
        if not seed.is_file() or seed.stat().st_size>65536 or json.loads(seed.read_text())!=realm(bundle):raise ValueError('Missing or changed seed; preserved')
        return
    if os.name=='nt' and sys.version_info<(3,12,4):raise ValueError('Protected setup requires newer Python')
    path.parent.parent.mkdir(mode=0o700,exist_ok=True);path.parent.mkdir(mode=0o700,exist_ok=True);path.mkdir(mode=0o700)
    bundle={'version':1,'origin':ORIGIN,'database':{key:secrets.token_hex(32) for key in ('admin','app','identity')},
            'users':{key:secrets.token_hex(32) for key in FIXTURES}}
    write('bundle.json',bundle);write('resolve-realm.json',realm(bundle));load()

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['setup'])
    group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true')
    args=parser.parse_args(argv)
    try:
        if not args.run:print(json.dumps({'dry_run':True,'action':'setup','cluster_changed':False,'compose_material_read':False}));return 0
        setup();print(json.dumps({'application_seed_ready':True,'existing_material_preserved':True,'cluster_changed':False}));return 0
    except Exception:
        print('Kubernetes seed failed; existing material preserved; raw output withheld.');return 1

if __name__=='__main__':raise SystemExit(main())
