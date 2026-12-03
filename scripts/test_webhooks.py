import json,tempfile,unittest
import io
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
import webhooks

class WebhookTests(unittest.TestCase):
 def test_enable_preview_identifies_its_scope_and_intended_mutation(self):
  output=io.StringIO()
  with redirect_stdout(output):self.assertEqual(webhooks.main(['enable','--tenant','northstar']),0)
  result=json.loads(output.getvalue());self.assertEqual(result['tenant_id'],'northstar');self.assertTrue(result['enable_subscriptions'])

 def test_dry_run_does_not_read_secrets_or_start_services(self):
  with patch.object(webhooks,'setup',side_effect=AssertionError('mutation')),patch.object(webhooks,'compose',side_effect=AssertionError('process')):
   self.assertEqual(webhooks.main(['setup']),0)
   self.assertEqual(webhooks.main(['start']),0)

 def test_configuration_is_stable_separate_and_partial_files_preserved(self):
  with tempfile.TemporaryDirectory() as folder,patch.object(webhooks,'ROOT',Path(folder)):
   webhooks.setup(['northstar','cedar'])
   path=Path(folder)/'secrets/webhooks';before={p.name:p.read_bytes() for p in path.iterdir()}
   webhooks.setup(['northstar','cedar']);self.assertEqual(before,{p.name:p.read_bytes() for p in path.iterdir()})
   worker=json.loads(before['worker.json']);receiver=json.loads(before['receiver.json'])
   self.assertNotEqual(worker['database_url'],receiver['database_url']);self.assertEqual(worker['keys'],receiver['keys'])
   self.assertNotEqual(worker['keys']['northstar'],worker['keys']['cedar'])
   (path/'receiver.json').write_text('{}')
   with self.assertRaises(ValueError):webhooks.setup(['northstar','cedar'])
   self.assertEqual((path/'receiver.json').read_text(),'{}')

 def test_changed_tenant_set_requires_explicit_reconciliation(self):
  with tempfile.TemporaryDirectory() as folder,patch.object(webhooks,'ROOT',Path(folder)):
   webhooks.setup(['northstar']);before=(Path(folder)/'secrets/webhooks/worker.json').read_bytes()
   with self.assertRaises(ValueError):webhooks.setup(['northstar','cedar'])
   self.assertEqual((Path(folder)/'secrets/webhooks/worker.json').read_bytes(),before)

 def test_compose_is_fixed_project_and_includes_oidc_overlays(self):
  command=webhooks.command('config','--quiet')
  self.assertIn('project-resolve',command)
  for name in ['compose.tls.yaml','compose.identity.yaml','compose.oidc.yaml','compose.webhooks.yaml']:
   self.assertIn(str(webhooks.ROOT/name),command)

 def test_private_runtime_has_no_host_ports_and_no_admin_environment(self):
  import yaml
  config=yaml.safe_load((webhooks.ROOT/'compose.webhooks.yaml').read_text())
  for name in ['webhook-worker','webhook-receiver']:
   service=config['services'][name]
   self.assertNotIn('ports',service);self.assertNotIn('environment',service)
   self.assertEqual(service['networks'],['data']);self.assertEqual(service['cap_drop'],['ALL']);self.assertTrue(service['read_only'])
