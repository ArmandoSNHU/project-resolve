"""Privileged local provisioning transactions; never exposed as customer API routes."""
import hashlib
import json
import re

ISSUER='https://localhost:8443/auth/realms/resolve'
FIELDS={'tenant_id','display_name','timezone','default_severity'}


def validate_request(data):
    if not isinstance(data,dict) or set(data)!=FIELDS or any(not isinstance(v,str) for v in data.values()):raise ValueError('Invalid provisioning fields')
    if not re.fullmatch(r'[a-z][a-z0-9-]{1,47}',data['tenant_id']) or data['tenant_id'] in ('northstar','cedar','master','resolve','enterprise'):raise ValueError('Invalid or reserved tenant')
    if not 1<=len(data['display_name'])<=120 or data['display_name']!=data['display_name'].strip() or any(ord(c)<32 for c in data['display_name']):raise ValueError('Invalid display name')
    if data['timezone'] not in ('UTC','America/Chicago','Europe/London') or data['default_severity'] not in ('S1','S2','S3'):raise ValueError('Invalid organization defaults')
    return dict(data)


def audit(conn,tenant,action,resource):
    conn.execute("INSERT INTO audit_events(tenant_id,action,resource_id,actor_issuer,actor_subject,actor_role) VALUES (%s,%s,%s,'local-operator','resolve-operator','operator')",(tenant,action,resource))


def lock(conn,tenant):
    conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",('provision:'+tenant,))


def provision(conn,data,subject):
    data=validate_request(data)
    if not isinstance(subject,str) or not 1<=len(subject)<=128:raise ValueError('Invalid subject')
    tenant=data['tenant_id'];fingerprint=hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    with conn.transaction():
        lock(conn,tenant)
        record=conn.execute('SELECT issuer,subject,request_hash FROM operator_provisioning WHERE tenant_id=%s',(tenant,)).fetchone()
        memberships=conn.execute('SELECT tenant_id,role,active FROM memberships WHERE issuer=%s AND subject=%s ORDER BY tenant_id',(ISSUER,subject)).fetchall()
        if record:
            if record!=(ISSUER,subject,fingerprint) or memberships!=[(tenant,'customer_admin',True)]:raise ValueError('Existing provisioning or membership differs; preserved')
            return {'created':False,'tenant_id':tenant,'membership_role':'customer_admin','audit_added':0}
        if memberships or conn.execute('SELECT 1 FROM organizations WHERE tenant_id=%s',(tenant,)).fetchone():raise ValueError('Unmanaged existing identity or organization; preserved')
        resource=conn.execute('INSERT INTO organizations(tenant_id,display_name,timezone,default_severity) VALUES (%s,%s,%s,%s) RETURNING id',(tenant,data['display_name'],data['timezone'],data['default_severity'])).fetchone()[0]
        conn.execute("INSERT INTO memberships(issuer,subject,tenant_id,role) VALUES (%s,%s,%s,'customer_admin')",(ISSUER,subject,tenant))
        conn.execute('INSERT INTO operator_provisioning(tenant_id,issuer,subject,request_hash) VALUES (%s,%s,%s,%s)',(tenant,ISSUER,subject,fingerprint))
        audit(conn,tenant,'operator.organization.provisioned',resource);audit(conn,tenant,'operator.membership.provisioned',resource)
        return {'created':True,'tenant_id':tenant,'membership_role':'customer_admin','audit_added':2}


def change_membership(conn,tenant,subject,active):
    if type(active) is not bool:raise ValueError('Explicit membership state required')
    with conn.transaction():
        lock(conn,tenant)
        record=conn.execute('SELECT issuer,subject FROM operator_provisioning WHERE tenant_id=%s',(tenant,)).fetchone()
        if record!=(ISSUER,subject):raise ValueError('Unmanaged identity; preserved')
        rows=conn.execute('SELECT tenant_id,role,active FROM memberships WHERE issuer=%s AND subject=%s ORDER BY tenant_id FOR UPDATE',(ISSUER,subject)).fetchall()
        if len(rows)!=1 or rows[0][:2]!=(tenant,'customer_admin'):raise ValueError('Membership differs; preserved')
        if rows[0][2]==active:return {'changed':False,'tenant_id':tenant,'active':active,'audit_added':0}
        resource=conn.execute('SELECT id FROM organizations WHERE tenant_id=%s',(tenant,)).fetchone()[0]
        conn.execute('UPDATE memberships SET active=%s WHERE issuer=%s AND subject=%s AND tenant_id=%s',(active,ISSUER,subject,tenant))
        audit(conn,tenant,'operator.membership.enabled' if active else 'operator.membership.disabled',resource)
        return {'changed':True,'tenant_id':tenant,'active':active,'audit_added':1}
