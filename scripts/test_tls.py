import json
from pathlib import Path
import socket
import ssl
import tempfile
import unittest
from unittest.mock import patch

import tls


class TLSChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (tls.ROOT/'artifacts').mkdir(exist_ok=True)
        cls.work=tempfile.TemporaryDirectory(dir=tls.ROOT/'artifacts')
        cls.root=Path(cls.work.name)
        with patch.object(tls,'ROOT',cls.root):
            tls.generate()

    @classmethod
    def tearDownClass(cls):cls.work.cleanup()

    def test_default_is_dry_run_without_process_or_files(self):
        with patch.object(tls.subprocess,'run',side_effect=AssertionError('process')):
            self.assertEqual(tls.main([]),0)

    def test_existing_certificates_never_replaced(self):
        path=self.root/'certs/resolve/server.key'; before=path.read_bytes()
        with patch.object(tls,'ROOT',self.root),self.assertRaises(ValueError):tls.generate()
        self.assertEqual(path.read_bytes(),before)

    def test_partial_existing_directory_preserved(self):
        with tempfile.TemporaryDirectory(dir=tls.ROOT/'artifacts') as temp:
            root=Path(temp);out=root/'certs/resolve';out.mkdir(parents=True);(out/'marker').write_text('keep')
            with patch.object(tls,'ROOT',root),self.assertRaises(ValueError):tls.generate()
            self.assertEqual((out/'marker').read_text(),'keep')

    def test_certificate_chain_sans_and_key_pair(self):
        with patch.object(tls,'ROOT',self.root):
            result=tls.verify_files()
        self.assertTrue(result['valid'])
        cert=ssl._ssl._test_decode_cert(str(self.root/'certs/resolve/server.crt'))
        self.assertIn(('DNS','localhost'),cert['subjectAltName'])
        self.assertIn(('IP Address','127.0.0.1'),cert['subjectAltName'])
        self.assertNotIn('PRIVATE KEY',json.dumps(result))

    def test_wrong_hostname_rejected_by_certificate_verifier(self):
        with patch.object(tls,'ROOT',self.root),self.assertRaises(ValueError):
            tls.verify_files(hostname='external.example')

    def test_mismatched_key_rejected(self):
        path=self.root/'certs/resolve/server.key';before=path.read_bytes()
        try:
            path.write_bytes((self.root/'certs/resolve/ca.key').read_bytes())
            with patch.object(tls,'ROOT',self.root),self.assertRaises(ValueError):tls.verify_files()
        finally:path.write_bytes(before)

    def test_resolved_path_escape_rejected(self):
        with patch.object(tls.Path,'resolve',return_value=Path('Z:/outside')):
            with self.assertRaises(ValueError):tls.certificate_dir()

    def test_compose_scope_and_leaf_only_mounts(self):
        cmd=tls.compose_command(True,'up','-d','--no-deps','web')
        self.assertEqual(cmd[cmd.index('--project-name')+1],'project-resolve')
        self.assertIn(str(tls.ROOT/'compose.tls.yaml'),cmd)
        overlay=(tls.ROOT/'compose.tls.yaml').read_text()
        self.assertIn('127.0.0.1:8443:8443',overlay)
        self.assertNotIn('ca.key',overlay)
        self.assertNotIn('source: ./certs'+chr(10),overlay)
        self.assertEqual(overlay.count('read_only: true'),3)

    def test_occupied_port_refuses_enable_before_compose(self):
        with patch.object(tls,'verify_files'),patch.object(tls,'check_port',side_effect=ValueError('occupied')),patch.object(tls,'run_compose') as run:
            self.assertEqual(tls.main(['enable','--run']),1)
            run.assert_not_called()

    def test_nginx_modern_tls_preserves_safe_logging(self):
        config=(tls.ROOT/'infra/nginx-tls.conf').read_text()
        self.assertIn('ssl_protocols TLSv1.2 TLSv1.3;',config)
        self.assertIn('listen 8443 ssl;',config)
        self.assertIn('access_log /dev/stdout resolve_safe;',config)
        for value in ('$request_uri','$http_authorization','ca.key'):
            self.assertNotIn(value,config)

    def test_remote_docker_overrides_cannot_select_another_engine(self):
        from types import SimpleNamespace
        with patch.dict(tls.os.environ,{'DOCKER_HOST':'ssh://remote','DOCKER_CONTEXT':'remote','DOCKER_TLS_VERIFY':'1'}),patch.object(tls.subprocess,'run',return_value=SimpleNamespace(returncode=0)) as run:
            tls.run_compose(True,'config','--quiet')
        args=run.call_args.args[0]
        self.assertIn('--host',args)
        self.assertEqual(args[args.index('--host')+1], 'npipe:////./pipe/docker_engine' if tls.os.name == 'nt' else 'unix:///var/run/docker.sock')
        self.assertNotIn('DOCKER_CONTEXT',run.call_args.kwargs['env'])
        self.assertNotIn('DOCKER_HOST',run.call_args.kwargs['env'])

    @unittest.skipUnless(tls.os.name == 'nt', 'Windows ACL version gate')
    def test_old_windows_python_refused_before_key_creation(self):
        with tempfile.TemporaryDirectory(dir=tls.ROOT/'artifacts') as temp:
            root=Path(temp)
            with patch.object(tls,'ROOT',root),patch('sys.version_info',(3,12,3)),patch.object(tls,'openssl') as call:
                with self.assertRaises(ValueError):tls.generate()
                call.assert_not_called()
            self.assertFalse((root/'certs/resolve').exists())

    def test_failure_cleanup_preserves_replaced_directory(self):
        with tempfile.TemporaryDirectory(dir=tls.ROOT/'artifacts') as temp:
            root=Path(temp); victim=root/'victim';victim.mkdir();(victim/'ca.key').write_text('sentinel')
            def interfere(*args):
                target=root/'certs/resolve'
                self.assertTrue(target.resolve().is_relative_to(tls.ROOT.resolve()))
                target.rename(root/'saved');victim.rename(target)
                raise ValueError('simulated directory substitution')
            with patch.object(tls,'ROOT',root),patch.object(tls,'check_tools'),patch.object(tls,'openssl',side_effect=interfere):
                with self.assertRaises(ValueError):tls.generate()
            self.assertTrue((root/'certs/resolve/ca.key').exists())
            self.assertEqual((root/'certs/resolve/ca.key').read_text(),'sentinel')


if __name__=='__main__':unittest.main()
