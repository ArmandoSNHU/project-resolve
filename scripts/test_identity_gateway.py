import unittest
from unittest.mock import patch
from pathlib import Path
import identity

class GatewayTests(unittest.TestCase):
    def test_dry_run_gateway_does_not_start_services(self):
        with patch.object(identity,'compose',side_effect=AssertionError('process')):
            self.assertEqual(identity.main(['gateway','--dry-run']),0)

    def test_migration_dry_run_and_backup_failure_are_safe(self):
        with patch.object(identity,'compose',side_effect=AssertionError('mutation')):
            self.assertEqual(identity.main(['migrate-api','--dry-run']),0)
        with patch.object(identity,'backup_restore',side_effect=ValueError('backup failed')),patch.object(identity,'compose') as compose:
            self.assertEqual(identity.main(['migrate-api','--run']),1)
            compose.assert_not_called()

    def test_gateway_configuration_contains_no_admin_or_insecure_auth_proxy(self):
        config=(identity.ROOT/'infra/nginx-identity.conf').read_text()
        self.assertIn('location /auth/',config)
        self.assertIn('return 404;',config)
        self.assertIn('if ($scheme != https)',config)
        self.assertIn('proxy_set_header X-Forwarded-Host localhost:8443;',config)
        self.assertIn('proxy_set_header X-Forwarded-Port 8443;',config)
        self.assertIn('error_log /dev/null;',config)
        self.assertNotIn('proxy_pass http://keycloak:9000',config)
        self.assertNotIn('$request_uri',config)

    def test_gateway_has_fixed_real_ca_verification(self):
        with patch.object(identity,'verify_gateway',return_value={'gateway_verified':True}) as verify:
            self.assertEqual(identity.main(['verify-gateway','--run']),0)
            verify.assert_called_once()

if __name__=='__main__':unittest.main()

class HttpIdentityModeTests(unittest.TestCase):
    def test_oidc_redirect_and_bootstrap_denial(self):
        identity.validate_http_identity(308,{'Location':'https://localhost:8443/'},'oidc')
        identity.validate_http_identity(404,{},'bootstrap')
        for status,headers,mode in [(200,{},'oidc'),(308,{'Location':'https://external.invalid/'},'oidc'),(308,{'Location':'https://localhost:8443/'},'bootstrap')]:
            with self.assertRaises(ValueError):identity.validate_http_identity(status,headers,mode)
