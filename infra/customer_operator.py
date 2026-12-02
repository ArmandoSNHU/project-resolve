"""Internal-only synthetic customer operator. Aggregate output, no credentials."""
import json
import os
from pathlib import Path
import re
import sys
import urllib.parse
import psycopg
from identity_operator import Client,ensure_profile
from resolve.provisioning import validate_request,provision,change_membership


def run(action):
    if action not in ('provision','enable','disable'):raise ValueError('Unknown customer action')
    value=json.loads(Path('/operator/customer.json').read_text())
    if set(value)!={'request','username','password'}:raise ValueError('Invalid customer manifest')
    data=validate_request(value['request']);username=data['tenant_id']+'-admin'
    if value['username']!=username or not isinstance(value['password'],str) or not re.fullmatch(r'[0-9a-f]{64}',value['password']):raise ValueError('Invalid manifest credentials')
    client=Client();client.login_service();ensure_profile(client)
    path='/admin/realms/resolve/users?'+urllib.parse.urlencode({'username':username,'exact':'true'})
    users=client.request(path)
    if not users and action=='provision':
        client.request('/admin/realms/resolve/users','POST',{'username':username,'enabled':True,'firstName':'Synthetic','lastName':data['tenant_id'],'email':username+'@resolve.invalid','emailVerified':True,'attributes':{'resolve.fixture':['tenant-v1']},'requiredActions':[], 'credentials':[{'type':'password','value':value['password'],'temporary':False}]})
        users=client.request(path)
    if len(users)!=1:raise ValueError('Customer identity absent or ambiguous')
    user=users[0]
    if user.get('username')!=username or not user.get('enabled') or user.get('attributes',{}).get('resolve.fixture')!=['tenant-v1']:raise ValueError('Unmanaged existing identity; preserved')
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL'],connect_timeout=5) as conn:
        if conn.execute('SELECT current_database()').fetchone()[0]!='resolve':raise ValueError('Unexpected operator database')
        result=provision(conn,data,user['id']) if action=='provision' else change_membership(conn,data['tenant_id'],user['id'],action=='enable')
    return {'status':'ok',**result,'username':username,'existing_credentials_preserved':True}


if __name__=='__main__':
    try:print(json.dumps(run(sys.argv[1])))
    except Exception:
        print(json.dumps({'status':'failed','detail':'Customer operation failed; raw output withheld'}));sys.exit(1)
