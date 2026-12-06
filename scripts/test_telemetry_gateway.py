from pathlib import Path
import unittest
class TelemetryGatewayTests(unittest.TestCase):
 def test_api_log_rotation_is_bounded(self):
  import yaml
  root=Path(__file__).resolve().parents[1]
  service=yaml.safe_load((root/'compose.yaml').read_text())['services']['api']
  self.assertEqual(service['logging'],{'driver':'json-file','options':{'max-size':'5m','max-file':'3'}})

 def test_internal_metrics_denied_in_all_gateway_modes(self):
  root=Path(__file__).resolve().parents[1]
  for path in (root/'infra').glob('nginx*.conf'):
   name=path.name;text=path.read_text()
   self.assertIn('location = /internal { return 404; }',text,name)
   self.assertIn('location ^~ /internal/ { return 404; }',text,name)
