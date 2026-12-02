"""One-shot isolated Kubernetes database initialization; no bootstrap credentials."""
import os
import psycopg
from identity_operator import database
from resolve.migrate import main as migrate
from kube_seed import FIXTURES,ORIGIN,subject

def memberships(conn):
    for name,assignment in FIXTURES.items():
        if assignment is None:continue
        tenant,role=assignment;key=(ORIGIN+'/auth/realms/resolve',subject(name),tenant)
        current=conn.execute('SELECT role,active FROM memberships WHERE issuer=%s AND subject=%s AND tenant_id=%s',key).fetchone()
        if current is None:
            conn.execute('INSERT INTO memberships(issuer,subject,tenant_id,role) VALUES (%s,%s,%s,%s)',(*key,role))
        elif current!=(role,True):raise ValueError('Existing membership differs; preserved')

def main():
    database();migrate()
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        if conn.execute('SELECT current_database()').fetchone()!=('resolve',):raise ValueError('Unexpected database')
        conn.execute('SELECT pg_advisory_xact_lock(80429443)')
        memberships(conn)
    print('Kubernetes numbered migrations and five memberships verified')

if __name__=='__main__':
    try:main()
    except Exception:
        print('Kubernetes initialization failed; raw output withheld; existing material retained')
        raise SystemExit(1)
