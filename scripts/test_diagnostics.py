import contextlib,io,json,os,socket,ssl,subprocess,unittest,shutil,tempfile,threading
from pathlib import Path
from unittest.mock import MagicMock,patch
import diagnostics as diag

class DiagnosticTests(unittest.TestCase):
 def test_dry_default_has_no_io_and_fixed_contract(self):
  with patch.object(diag,'run_bounded',side_effect=AssertionError('I/O')),contextlib.redirect_stdout(io.StringIO()) as output:
   self.assertEqual(diag.main([]),0)
  result=json.loads(output.getvalue());self.assertTrue(result['dry_run']);self.assertEqual(result['origin'],'https://localhost:8443')

 def test_invalid_targets_and_options_fail_without_echo_or_io(self):
  for args in [['--target','https://example.com'],['--target','compose;secret'],['--port','443'],['--worker'],['--run','--dry-run']]:
   with patch.object(diag,'run_bounded',side_effect=AssertionError('I/O')),contextlib.redirect_stdout(io.StringIO()) as output:
    self.assertEqual(diag.main(args),2)
   self.assertEqual(json.loads(output.getvalue())['error'],'invalid_arguments')
   self.assertNotIn('secret',output.getvalue())

 def test_non_loopback_dns_is_refused_before_connection(self):
  with patch.object(diag.socket,'getaddrinfo',return_value=[(socket.AF_INET,socket.SOCK_STREAM,6,'',('203.0.113.1',8443))]),patch.object(diag.socket,'socket',side_effect=AssertionError('connect')):
   result=diag.probe('compose')
  self.assertEqual(result['checks'][0]['code'],'unsafe_dns_answer');self.assertFalse(result['ok'])
  self.assertTrue(all(c['status']=='skipped' for c in result['checks'][1:]))

 def test_dns_failure_and_ipv6_only_do_not_connect(self):
  for effect in [socket.gaierror('private detail'),None]:
   answer=[(socket.AF_INET6,socket.SOCK_STREAM,6,'',('::1',8443,0,0))]
   with patch.object(diag.socket,'getaddrinfo',side_effect=effect,return_value=answer),patch.object(diag.socket,'socket',side_effect=AssertionError('connect')):
    result=diag.probe('compose')
   self.assertFalse(result['ok']);self.assertNotIn('private detail',json.dumps(result))

 def test_tcp_refusal_timeout_and_tls_failure_are_distinguished(self):
  for error,code in [(ConnectionRefusedError('private detail'),'connection_refused'),(TimeoutError('private detail'),'timeout')]:
   sock=MagicMock();sock.connect.side_effect=error
   with patch.object(diag.socket,'getaddrinfo',return_value=[(socket.AF_INET,socket.SOCK_STREAM,6,'',('127.0.0.1',8443))]),patch.object(diag.socket,'socket',return_value=sock):result=diag.probe('compose')
   self.assertEqual(result['checks'][1]['code'],code);sock.close.assert_called();self.assertNotIn('private detail',json.dumps(result))
  with patch.object(diag,'tls_context',side_effect=ssl.SSLCertVerificationError('private detail')),patch.object(diag.socket,'socket',return_value=MagicMock()):
   result=diag.probe('compose')
  self.assertEqual(result['checks'][2]['code'],'certificate_invalid');self.assertEqual(result['checks'][3]['status'],'skipped')

 def test_http_redirect_and_unhealthy_status_are_not_followed_or_read(self):
  for status,code in [(200,'ready'),(302,'redirect_refused'),(503,'http_unhealthy')]:
   context=MagicMock();context.wrap_socket.return_value.getpeercert.side_effect=lambda binary_form=False:b'certificate' if binary_form else {'notAfter':'Jan 1 00:00:00 2030 GMT'}
   context.wrap_socket.return_value.version.return_value='TLSv1.3'
   response=MagicMock();response.status=status;response.read.side_effect=AssertionError('body read')
   with patch.object(diag.socket,'socket',return_value=MagicMock()),patch.object(diag,'tls_context',return_value=context),patch.object(diag.http.client,'HTTPResponse',return_value=response):result=diag.probe('compose')
   self.assertEqual(result['checks'][3]['code'],code);self.assertEqual(result['ok'],status==200);response.read.assert_not_called()
   self.assertEqual(len(result['checks']),4)

 def test_deadline_is_sanitized_and_child_environment_has_no_key_logging(self):
  with patch.dict(os.environ,{'SSLKEYLOGFILE':'secret-key-log','HTTP_PROXY':'http://secret','PYTHONPATH':'private'}),patch.object(diag.subprocess,'run',side_effect=subprocess.TimeoutExpired('private',20)) as run:
   result=diag.run_bounded('compose')
  self.assertEqual(result['error'],'deadline_exceeded');self.assertEqual(run.call_args.kwargs['timeout'],20)
  for key in ('SSLKEYLOGFILE','HTTP_PROXY','PYTHONPATH'):self.assertNotIn(key,run.call_args.kwargs['env'])
  self.assertNotIn('private',json.dumps(result))

 def test_context_verifies_hostname_and_does_not_enable_tls_key_log(self):
  context=MagicMock()
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);ca=root/'certs/resolve/ca.crt';ca.parent.mkdir(parents=True);ca.write_text('fixture')
   with patch.object(diag,'ROOT',root),patch.object(diag.ssl,'SSLContext',return_value=context),patch.dict(os.environ,{'SSLKEYLOGFILE':'never-created'}):diag.tls_context()
  context.load_verify_locations.assert_called_once()
  self.assertEqual(context.verify_mode,ssl.CERT_REQUIRED);self.assertTrue(context.check_hostname)

 def test_tls_reset_is_not_reported_as_missing_ca(self):
  context=MagicMock();context.wrap_socket.side_effect=ConnectionResetError('private detail')
  with patch.object(diag.socket,'socket',return_value=MagicMock()),patch.object(diag,'tls_context',return_value=context):result=diag.probe('compose')
  self.assertEqual(result['checks'][2]['code'],'tls_failed')

 def test_missing_ca_and_tls_protocol_errors(self):
  for error,code in [(ValueError('private'),'ca_unavailable'),(OSError('private'),'ca_unavailable')]:
   with patch.object(diag.socket,'socket',return_value=MagicMock()),patch.object(diag,'tls_context',side_effect=error):result=diag.probe('compose')
   self.assertEqual(result['checks'][2]['code'],code);self.assertNotIn('private',json.dumps(result))
  context=MagicMock();context.wrap_socket.side_effect=ssl.SSLError('private')
  with patch.object(diag.socket,'socket',return_value=MagicMock()),patch.object(diag,'tls_context',return_value=context):result=diag.probe('compose')
  self.assertEqual(result['checks'][2]['code'],'tls_failed')

 def test_http_timeout_and_malformed_protocol_are_sanitized(self):
  for error,code in [(TimeoutError('private'),'timeout'),(diag.http.client.BadStatusLine('private'),'http_protocol_error')]:
   context=MagicMock();context.wrap_socket.return_value.getpeercert.side_effect=lambda binary_form=False:b'cert' if binary_form else {}
   context.wrap_socket.return_value.version.return_value='TLSv1.3';response=MagicMock();response.begin.side_effect=error
   with patch.object(diag.socket,'socket',return_value=MagicMock()),patch.object(diag,'tls_context',return_value=context),patch.object(diag.http.client,'HTTPResponse',return_value=response):result=diag.probe('compose')
   self.assertEqual(result['checks'][3]['code'],code);self.assertNotIn('private',json.dumps(result));response.close.assert_called()

 def test_worker_failure_or_malformed_output_is_sanitized(self):
  for status,output in [(1,b'private'),(0,b'not json'),(0,b'{}'),(0,b'[]'),(0,b'null'),(0,b'{"target":"compose","ok":true,"checks":null}')]:
   with patch.object(diag.subprocess,'run',return_value=subprocess.CompletedProcess([],status,stdout=output,stderr=b'private')):result=diag.run_bounded('compose')
   self.assertEqual(result['error'],'probe_unavailable');self.assertNotIn('private',json.dumps(result))

class DiagnosticShellTests(unittest.TestCase):
 def test_powershell_unknown_arguments_are_rejected(self):
  pwsh=shutil.which('pwsh')
  if not pwsh:self.skipTest('PowerShell required')
  for args in [['-Target','compose','-Unexpected','secret-marker'],['compose','secret-marker'],['-Target','secret-marker'],['-Run','-DryRun']]:
   result=subprocess.run([pwsh,'-NoProfile','-File',str(diag.ROOT/'scripts/diagnose.ps1'),*args],capture_output=True,timeout=15)
   self.assertEqual(result.returncode,2)
   self.assertEqual(json.loads(result.stdout)['error'],'invalid_arguments');self.assertNotIn(b'secret-marker',result.stdout+result.stderr)

 def test_both_shell_wrappers_default_to_same_preview_contract(self):
  bash=Path('C:/Program Files/Git/bin/bash.exe') if os.name=='nt' else shutil.which('bash')
  pwsh=shutil.which('pwsh')
  if not bash or not Path(bash).exists() or not pwsh:self.skipTest('Both shells required')
  commands=[[pwsh,'-NoProfile','-File',str(diag.ROOT/'scripts/diagnose.ps1'),'-Target','compose'],[str(bash),str(diag.ROOT/'scripts/diagnose.sh'),'--target','compose']]
  for command in commands:
   result=subprocess.run(command,capture_output=True,timeout=15)
   self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
   value=json.loads(result.stdout);self.assertTrue(value['dry_run']);self.assertFalse(value['network_accessed']);self.assertEqual(value['checks'],list(diag.LAYERS))

class DiagnosticSocketTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  import tls
  cls.temp=tempfile.TemporaryDirectory(dir=diag.ROOT/'artifacts');cls.root=Path(cls.temp.name)
  with patch.object(tls,'ROOT',cls.root):tls.generate()
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()

 def fixture(self,status=200,trusted=True):
  listener=socket.socket();listener.bind(('127.0.0.1',0));listener.listen(1);listener.settimeout(5)
  port=listener.getsockname()[1];requests=[]
  context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
  context.load_cert_chain(str(self.root/'certs/resolve/server.crt'),str(self.root/'certs/resolve/server.key'))
  def serve():
   try:
    raw,_=listener.accept()
    with raw:
     try:
      with context.wrap_socket(raw,server_side=True) as secured:
       secured.settimeout(3);requests.append(secured.recv(4096))
       secured.sendall(f'HTTP/1.1 {status} Fixture\r\nLocation: https://example.invalid/private\r\nContent-Length: 19\r\nConnection: close\r\n\r\nprivate-body-marker'.encode())
     except (ssl.SSLError,OSError):pass
   finally:listener.close()
  thread=threading.Thread(target=serve,daemon=True);thread.start()
  try:
   with patch.dict(diag.TARGETS,{'compose':port}),patch.object(diag,'ROOT',self.root):
    if trusted:result=diag.probe('compose')
    else:
     with patch.object(diag,'tls_context',return_value=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)):result=diag.probe('compose')
  finally:thread.join(6)
  self.assertFalse(thread.is_alive());self.assertNotIn('private-body-marker',json.dumps(result));self.assertNotIn('example.invalid',json.dumps(result))
  return result,requests

 def test_real_tls_http_success_and_no_credential_headers(self):
  result,requests=self.fixture();self.assertTrue(result['ok']);self.assertEqual(result['checks'][-1]['http_status'],200)
  self.assertEqual(len(requests),1);self.assertTrue(requests[0].startswith(b'GET /health/ready HTTP/1.1'))
  self.assertNotIn(b'Authorization',requests[0]);self.assertNotIn(b'Cookie',requests[0])

 def test_real_redirect_and_unhealthy_status(self):
  for status,code in [(302,'redirect_refused'),(503,'http_unhealthy')]:
   result,requests=self.fixture(status);self.assertEqual(result['checks'][-1]['code'],code);self.assertEqual(len(requests),1)

 def test_real_untrusted_tls_sends_no_http(self):
  result,requests=self.fixture(trusted=False);self.assertEqual(result['checks'][2]['code'],'certificate_invalid');self.assertEqual(requests,[])
