import os
import psycopg
from test_authorization import auth,headers

def test_delivery_status_is_tenant_bound_and_metadata_only(auth):
 c,grant,_,_=auth;grant('northstar','customer_admin')
 ticket=c.post('/api/v1/tickets',headers=headers(),json={'title':'Delivery metadata fixture'}).json()
 with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
  event=conn.execute('SELECT id FROM outbox_events WHERE ticket_id=%s',(ticket['id'],)).fetchone()[0]
  conn.execute("INSERT INTO webhook_deliveries(event_id,tenant_id) VALUES (%s,'northstar')",(event,))
 try:
  response=c.get('/api/v1/integration',headers=headers());assert response.status_code==200
  data=response.json();assert data['counts']['pending']>=1 and type(data['enabled']) is bool
  row=next(row for row in data['deliveries'] if row['event_id']==str(event))
  assert set(row)=={'event_id','status','attempts','last_result','updated_at'}
  assert 'checked_at' in data and 'secret' not in str(data) and 'payload' not in str(data)
  assert c.get('/api/v1/integration',headers=headers('cedar')).status_code==403
  grant('cedar','customer_admin')
  cedar=c.get('/api/v1/integration',headers=headers('cedar')).json()
  assert all(row['event_id']!=str(event) for row in cedar['deliveries'])
  grant('northstar','customer_member')
  assert c.get('/api/v1/integration',headers=headers('northstar')).status_code==403
 finally:
  with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:conn.execute('DELETE FROM webhook_deliveries WHERE event_id=%s',(event,))
