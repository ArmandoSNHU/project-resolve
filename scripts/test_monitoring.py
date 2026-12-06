import contextlib,io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import monitoring as m

class MonitoringTests(unittest.TestCase):
 def test_preview_has_no_side_effects(self):
  with patch.object(m,'start',side_effect=AssertionError('runtime')),contextlib.redirect_stdout(io.StringIO()) as out:
   self.assertEqual(m.main(['start']),0)
  self.assertTrue(json.loads(out.getvalue())['dry_run'])

 def test_secrets_stable_and_partial_state_refused(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(m,'ROOT',Path(tmp)),patch.object(m,'grafana_volume_exists',return_value=False):
   m.setup();folder=m.secret_dir();before={p.name:p.read_bytes() for p in folder.iterdir()};m.setup()
   self.assertEqual(before,{p.name:p.read_bytes() for p in folder.iterdir()})
   (folder/'admin-password').unlink()
   with self.assertRaises(ValueError):m.setup()

 def test_missing_secrets_never_replace_preserved_grafana_credentials(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(m,'ROOT',Path(tmp)),patch.object(m,'grafana_volume_exists',return_value=True):
   with self.assertRaises(ValueError):m.setup()
   self.assertFalse(m.secret_dir().exists())

 def test_read_only_secret_loader_and_live_guard_precede_credentials(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(m,'ROOT',Path(tmp)):
   with self.assertRaises(ValueError):m.validate_secrets()
   self.assertFalse(m.secret_dir().exists())
  with patch.object(m,'guard',side_effect=ValueError('not owned')),patch.object(m,'validate_secrets',side_effect=AssertionError('read secrets')):
   with self.assertRaises(ValueError):m.request('/api/dashboards/uid/resolve-overview')

 def test_runtime_refuses_published_prometheus_or_unknown_network(self):
  value={'Config':{'Image':m.PROMETHEUS_IMAGE},'State':{'Running':True},'HostConfig':{'PortBindings':{}},'NetworkSettings':{'Networks':{'project-resolve_telemetry':{}}}}
  m.validate_runtime(value,'prometheus')
  value['HostConfig']['PortBindings']={'9090/tcp':[{'HostIp':'0.0.0.0','HostPort':'9090'}]}
  with self.assertRaises(ValueError):m.validate_runtime(value,'prometheus')

 def test_grafana_requires_effective_loopback_publication(self):
  ports={'3000/tcp':[{'HostIp':'127.0.0.1','HostPort':'3001'}]}
  value={'Config':{'Image':m.GRAFANA_IMAGE},'State':{'Running':True},'HostConfig':{'PortBindings':ports},'NetworkSettings':{'Ports':{},'Networks':{'project-resolve_telemetry':{},'project-resolve_monitoring-edge':{}}}}
  with self.assertRaises(ValueError):m.validate_runtime(value,'grafana')
  value['NetworkSettings']['Ports']=ports
  m.validate_runtime(value,'grafana')
  value['HostConfig']['PortBindings']={};value['NetworkSettings']['Networks']['foreign']={}
  with self.assertRaises(ValueError):m.validate_runtime(value,'prometheus')

 def test_api_identity_or_network_drift_refused(self):
  current={'Config':{'Env':['RESOLVE_AUTH_MODE=oidc','RESOLVE_BOOTSTRAP_ENABLED=false']},'NetworkSettings':{'Networks':{'project-resolve_edge':{},'project-resolve_data':{},'project-resolve_identity-data':{}}}}
  desired={'environment':{'RESOLVE_AUTH_MODE':'oidc','RESOLVE_BOOTSTRAP_ENABLED':'false'},'networks':{'edge':{},'data':{},'identity-data':{},'telemetry':{}}}
  m.validate_api(current,desired)
  current['Config']['Env'][0]='RESOLVE_AUTH_MODE=bootstrap'
  with self.assertRaises(ValueError):m.validate_api(current,desired)

 def test_overlay_is_private_pinned_and_bounded(self):
  import yaml
  d=yaml.safe_load((m.ROOT/'compose.monitoring.yaml').read_text())
  self.assertTrue(d['networks']['telemetry']['internal'])
  for name in ('prometheus','grafana'):
   s=d['services'][name];self.assertIn('@sha256:',s['image']);self.assertEqual(s['networks'],['telemetry'] if name=='prometheus' else ['telemetry','monitoring-edge']);self.assertTrue(s['read_only']);self.assertEqual(s['cap_drop'],['ALL']);self.assertEqual(s['security_opt'],['no-new-privileges:true']);self.assertIn('mem_limit',s);self.assertIn('pids_limit',s)
  self.assertNotIn('ports',d['services']['prometheus'])
  self.assertEqual(d['services']['grafana']['ports'],['127.0.0.1:3001:3000'])

 def test_prometheus_fixed_target_and_retention(self):
  import yaml
  config=yaml.safe_load((m.ROOT/'infra/monitoring/prometheus.yml').read_text())
  self.assertNotIn('remote_write',config)
  self.assertEqual(config['scrape_configs'][0]['static_configs'],[{'targets':['api:8000']}])
  self.assertEqual(config['scrape_configs'][0]['metrics_path'],'/internal/metrics')
  self.assertFalse(config['scrape_configs'][0]['follow_redirects'])

 def test_access_only_fixed_paths(self):
  for path in ('https://evil.invalid','//evil.invalid','/api/admin/settings','/api/datasources/proxy/uid/other/api/v1/query'):
   with self.assertRaises(ValueError):m.request(path)

 def test_historical_query_is_fixed_and_time_bounded(self):
  import time
  now=int(time.time())
  self.assertTrue(m.allowed_path(m.history_path(now-60,now)))
  for start,end in [(now-800,now),(now,now-1),(now-20,now+60)]:
   with self.assertRaises(ValueError):m.history_path(start,end)
  self.assertFalse(m.allowed_path(m.history_path(now-60,now).replace('step=5','step=0.001')))

 def test_volume_ownership_refused(self):
  good={'Labels':{'com.docker.compose.project':'project-resolve','com.docker.compose.volume':'prometheus-data'}}
  m.validate_volume(good,'prometheus-data')
  with self.assertRaises(ValueError):m.validate_volume({'Labels':{}},'prometheus-data')
