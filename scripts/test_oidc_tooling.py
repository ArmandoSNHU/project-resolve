import base64
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import oidc_tooling as tooling


def token():
    part=base64.urlsafe_b64encode(json.dumps({'iss':tooling.ISSUER,'aud':'resolve-api','azp':'resolve-web','exp':time.time()+120}).encode()).decode().rstrip('=')
    return 'header.'+part+'.signature'

class OidcToolingTests(unittest.TestCase):
    def test_reads_once_and_removes_transient_credentials(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(tooling,'ROOT',Path(folder)):
            file=Path(folder)/'secrets/identity/tool-tokens.json';file.parent.mkdir(parents=True)
            file.write_text(json.dumps({'token':token(),'cedar_token':token()}))
            values=tooling.consume()
            self.assertEqual(values['base_url'],'https://localhost:8443')
            self.assertFalse(file.exists())

    def test_malformed_or_expired_file_is_removed_without_fallback(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(tooling,'ROOT',Path(folder)):
            file=Path(folder)/'secrets/identity/tool-tokens.json';file.parent.mkdir(parents=True)
            for value in ['{}','not-json',json.dumps({'token':'old','cedar_token':'old'})]:
                file.write_text(value)
                with self.assertRaises(ValueError):tooling.consume()
                self.assertFalse(file.exists())

    def test_bootstrap_reader_refuses_oidc_mode(self):
        import postman_check
        with patch.object(postman_check.selection,'read_mode',return_value='oidc'):
            with self.assertRaises(ValueError):postman_check.read_secrets()

    def test_oidc_command_uses_ca_and_never_disables_verification(self):
        import postman_check
        args=postman_check.command(Path('postman.exe'),Path('env.json'),Path('report.json'),oidc=True)
        self.assertIn('--ssl-extra-ca-certs',args)
        self.assertNotIn('--insecure',args)

    def test_collection_asserts_oidc_memberships_and_identity_health(self):
        import postman_check
        collection=json.loads(postman_check.COLLECTION.read_text())
        scripts={i['name']:' '.join(i['event'][0]['script']['exec']) for i in collection['item']}
        self.assertIn('memberships',scripts['Current tenant'])
        self.assertIn('auth_mode',scripts['Current tenant'])
        self.assertIn('Identity',scripts['Service checks'])

    def test_smoke_dry_run_never_consumes_or_restarts(self):
        import smoke
        with patch.object(tooling,'consume',side_effect=AssertionError('read')),patch.object(smoke,'restart_api',side_effect=AssertionError('restart')):
            self.assertEqual(smoke.main(['--oidc','--restart']),0)

    def test_smoke_wrong_role_fails_before_writes(self):
        import smoke
        calls=[]
        def request(path,token=None,method='GET',data=None):
            calls.append(method)
            if path=='/api/v1/me':return 200,{'memberships':[{'tenant_id':'northstar','role':'customer_member'}]}
            return 200,{}
        with self.assertRaises(ValueError):smoke.oidc_checks(request,{'token':'north','cedar_token':'cedar'},False)
        self.assertNotIn('POST',calls)

    def test_postman_preflight_failure_removes_oidc_handoff(self):
        import postman_check
        with tempfile.TemporaryDirectory() as folder,patch.object(tooling,'ROOT',Path(folder)),patch.object(postman_check,'ROOT',Path(folder)):
            file=Path(folder)/'secrets/identity/tool-tokens.json';file.parent.mkdir(parents=True);file.write_text('private')
            with patch.object(postman_check,'validate_collection',side_effect=ValueError('invalid')):
                self.assertEqual(postman_check.main(['--run','--oidc']),1)
            self.assertFalse(file.exists())

    def test_cleanup_failure_cannot_report_success(self):
        import smoke
        with patch.object(smoke.selection,'read_mode',return_value='oidc'),patch.object(tooling,'consume',return_value={}),patch.object(smoke,'oidc_requester'),patch.object(smoke,'oidc_checks',return_value={}),patch.object(tooling,'discard',side_effect=OSError('denied')):
            self.assertEqual(smoke.main(['--oidc','--run']),1)
