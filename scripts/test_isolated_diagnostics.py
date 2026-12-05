import contextlib,importlib.util,io,json,socket,subprocess,sys,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'diagnostics'))
import fixture
import probe
import isolated_diagnostics as operator

class IsolatedDiagnosticsTests(unittest.TestCase):
 def test_target_guard_rejects_weakened_hardening(self):
  import copy
  value={'Id':'owned','State':{'Running':True},'Mounts':[],'Config':{'User':'10003:10003'},'NetworkSettings':{'Networks':{'project-resolve_diagnostics':{'NetworkID':'network'}}},'HostConfig':{'ReadonlyRootfs':True,'Privileged':False,'PortBindings':{},'CapAdd':None,'CapDrop':['ALL'],'SecurityOpt':['no-new-privileges:true'],'Memory':67108864,'NanoCpus':250000000,'PidsLimit':32,'PidMode':'','IpcMode':'private','UTSMode':'','Devices':[],'DeviceRequests':None,'Tmpfs':{'/tmp':'size=16m,mode=1777'}}}
  operator.validate_target(value,'network')
  for field,bad in [('CapAdd',['SYS_ADMIN']),('CapDrop',[]),('SecurityOpt',[]),('Memory',0),('NanoCpus',0),('PidsLimit',0),('PidMode','host'),('IpcMode','host'),('UTSMode','host'),('Devices',[{}]),('Tmpfs',{})]:
   changed=copy.deepcopy(value);changed['HostConfig'][field]=bad
   with self.assertRaises(ValueError,msg=field):operator.validate_target(changed,'network')

 def test_preview_never_touches_docker_or_network(self):
  with patch.object(operator,'execute',side_effect=AssertionError('Docker')),contextlib.redirect_stdout(io.StringIO()) as out:
   self.assertEqual(operator.main(['start']),0)
  self.assertTrue(json.loads(out.getvalue())['dry_run'])
  with patch.object(probe,'bounded',side_effect=AssertionError('network')),contextlib.redirect_stdout(io.StringIO()) as out:
   self.assertEqual(probe.main(['--target','fixture']),0)
  self.assertTrue(json.loads(out.getvalue())['dry_run'])

 def test_profile_allowlist_rejects_arbitrary_targets(self):
  for profile,target in [('fixture','api'),('internal','fixture'),('fixture','http://example.com'),('unknown','api')]:
   with self.assertRaises(ValueError):probe.target(profile,target)

 def test_dns_refuses_external_loopback_linklocal_and_mixed(self):
  for addresses in [['8.8.8.8'],['127.0.0.1'],['169.254.1.2'],['224.0.0.1'],['172.20.0.2','8.8.8.8']]:
   with patch.object(probe.socket,'getaddrinfo',return_value=[(socket.AF_INET,socket.SOCK_STREAM,6,'',(ip,8091)) for ip in addresses]),patch.object(probe.socket,'socket',side_effect=AssertionError('connection')):
    result=probe.measure('fixture','fixture')
   self.assertEqual(result['checks'][0]['code'],'unsafe_dns_answer');self.assertFalse(result['ok'])

 def test_mode_changes_are_fixed_and_malformed_state_fails_closed(self):
  with tempfile.TemporaryDirectory() as folder,patch.object(fixture,'MODE_FILE',Path(folder)/'mode'):
   self.assertEqual(fixture.mode(),'healthy');fixture.set_mode('slow');self.assertEqual(fixture.mode(),'slow')
   before=fixture.MODE_FILE.read_bytes()
   with self.assertRaises(ValueError):fixture.set_mode('rm -rf /')
   self.assertEqual(fixture.MODE_FILE.read_bytes(),before)
   fixture.MODE_FILE.write_text('unexpected');self.assertEqual(fixture.mode(),'unavailable')
   fixture.set_mode('healthy');self.assertEqual(fixture.mode(),'healthy')

 def test_actual_http_modes_and_reset_leave_health_live_available(self):
  import http.client
  with tempfile.TemporaryDirectory() as folder,patch.object(fixture,'MODE_FILE',Path(folder)/'mode'):
   server=fixture.Server(('127.0.0.1',0),fixture.Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
   def request(path='/'):
    conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=.2)
    try:conn.request('GET',path);response=conn.getresponse();return response.status
    finally:conn.close()
   try:
    for mode,status in [('healthy',200),('unavailable',503),('redirect',302)]:
     fixture.set_mode(mode);self.assertEqual(request(),status);self.assertEqual(request('/health/live'),200)
     fixture.set_mode('healthy');self.assertEqual(request(),200)
    fixture.set_mode('malformed')
    with self.assertRaises(http.client.BadStatusLine):request()
    fixture.set_mode('slow')
    with self.assertRaises(TimeoutError):request()
    fixture.set_mode('healthy');self.assertEqual(request(),200)
   finally:server.shutdown();server.server_close();thread.join(2)

 def test_network_labels_and_attachments_require_project_ownership(self):
  valid={'Internal':True,'Labels':{'com.docker.compose.project':'project-resolve','com.docker.compose.network':'diagnostics'},'Containers':{'owned':{}}}
  operator.validate_network(valid,'diagnostics',{'owned':'project-resolve'})
  for item,owners in [({**valid,'Internal':False},{'owned':'project-resolve'}),(valid,{'owned':'other'}),({**valid,'Labels':{}},{'owned':'project-resolve'})]:
   with self.assertRaises(ValueError):operator.validate_network(item,'diagnostics',owners)

 def test_deadline_failure_and_no_credential_environment(self):
  with patch.object(probe.subprocess,'run',side_effect=subprocess.TimeoutExpired('private',20)) as run:
   result=probe.bounded('fixture','fixture')
  self.assertEqual(result['error'],'deadline_exceeded');self.assertNotIn('private',json.dumps(result))
  self.assertEqual(run.call_args.kwargs['timeout'],20)

 def test_manifests_keep_fault_target_off_application_networks(self):
  import yaml
  data=yaml.safe_load((ROOT/'compose.diagnostics.yaml').read_text())
  self.assertTrue(data['networks']['diagnostics']['internal'])
  for name,service in data['services'].items():
   self.assertEqual(service['networks'],['data'] if name=='internal-probe' else ['diagnostics'])
   self.assertNotIn('ports',service);self.assertNotIn('volumes',service);self.assertNotIn('privileged',service)
   self.assertTrue(service['read_only']);self.assertEqual(service['cap_drop'],['ALL']);self.assertNotEqual(service['user'],'0')
