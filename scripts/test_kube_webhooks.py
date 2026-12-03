import unittest
from unittest.mock import patch
import kube_webhooks as operator

class KubernetesWebhookOperatorTests(unittest.TestCase):
 def test_default_preview_never_executes_cluster_action(self):
  with patch.object(operator,'execute',side_effect=AssertionError('cluster action')):
   self.assertEqual(operator.main(['enable','--tenant','northstar']),0)

 def test_scope_rejects_sql_and_unrelated_actions(self):
  for action,tenant,event in [('delete','northstar',None),('enable',"northstar';DROP TABLE tickets;--",None),('retry','northstar','bad'),('enable','northstar','00000000-0000-0000-0000-000000000001')]:
   with self.assertRaises(ValueError):operator.query(action,tenant,event,run=True)

 def test_preview_and_status_queries_are_readonly(self):
  for action in ('status','enable','disable','retry'):
   query=operator.query(action,'northstar','00000000-0000-0000-0000-000000000001' if action=='retry' else None,run=False)
   self.assertIn('READ ONLY',query)
   self.assertNotIn('INSERT INTO',query);self.assertNotIn('UPDATE webhook',query)
  self.assertIn('READ ONLY',operator.query('status','northstar',run=True))

 def test_changes_are_atomic_scoped_audited_and_retry_dead_only(self):
  for action in ('enable','disable','retry'):
   query=operator.query(action,'northstar','00000000-0000-0000-0000-000000000001' if action=='retry' else None,run=True)
   self.assertTrue(query.startswith('BEGIN;'));self.assertTrue(query.endswith('COMMIT;'))
   self.assertIn('FOR UPDATE',query);self.assertIn('INSERT INTO audit_events',query)
   self.assertIn('northstar',query);self.assertIn('webhook.'+action,query)
   self.assertNotIn('DELETE',query);self.assertNotIn('DROP',query)
   if action=='retry':self.assertIn("status='dead'",query);self.assertIn('attempts=0',query)

 def test_parser_returns_only_json_metadata(self):
  self.assertEqual(operator.parse_result('BEGIN\nDO\n{"changed":true}\n{"enabled":true}\nCOMMIT'),{'changed':True,'enabled':True})
  with self.assertRaises(ValueError):operator.parse_result('BEGIN\nCOMMIT')
