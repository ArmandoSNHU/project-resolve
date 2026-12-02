import unittest
from unittest.mock import patch
import auth_mode

class AuthModeTests(unittest.TestCase):
    def setUp(self):
        patcher=patch.object(auth_mode,'save_mode',create=True)
        patcher.start();self.addCleanup(patcher.stop)

    def test_bootstrap_proxy_has_no_identity_dependency(self):
        overlay=(auth_mode.identity.ROOT/'compose.bootstrap.yaml').read_text()
        self.assertIn('source: ./infra/nginx-tls.conf',overlay)
        config=(auth_mode.identity.ROOT/'infra/nginx-tls.conf').read_text()
        self.assertNotIn('keycloak:',config)

    def test_selected_oidc_blocks_legacy_recreation(self):
        import selection,lab,tls,identity
        with patch.object(selection,'read_mode',return_value='oidc'),patch('subprocess.run') as run:
            for action in ('up','restart','start'):
                with self.assertRaises(ValueError):lab.compose(action,'web')
                with self.assertRaises(ValueError):tls.run_compose(True,action,'web')
                with self.assertRaises(ValueError):identity.compose(action,'api')
            run.assert_not_called()

    def test_dry_run_never_contacts_services(self):
        with patch.object(auth_mode,'execute',side_effect=AssertionError('side effect')):
            for mode in ('oidc','bootstrap'):
                self.assertEqual(auth_mode.main([mode,'--dry-run']),0)

    def test_untrusted_certificate_prevents_every_mutation(self):
        with patch.object(auth_mode,'verify_system_trust',side_effect=ValueError('untrusted')), patch.object(auth_mode.identity,'backup_restore') as backup, patch.object(auth_mode,'compose') as compose:
            self.assertEqual(auth_mode.main(['oidc','--run']),1)
            backup.assert_not_called();compose.assert_not_called()

    def test_backup_failure_prevents_service_recreation(self):
        with patch.object(auth_mode,'verify_system_trust'),patch.object(auth_mode.identity,'operator'),patch.object(auth_mode.identity,'backup_restore',side_effect=ValueError('backup')),patch.object(auth_mode,'compose') as compose:
            self.assertEqual(auth_mode.main(['oidc','--run']),1)
            self.assertFalse(any('up' in call.args for call in compose.call_args_list))

    def test_cutover_backs_up_both_databases_and_restarts_in_order(self):
        with patch.object(auth_mode,'verify_system_trust'),patch.object(auth_mode.identity,'operator'),patch.object(auth_mode.identity,'backup_restore') as backup,patch.object(auth_mode,'compose') as compose,patch.object(auth_mode,'verify_mode') as verify:
            auth_mode.execute('oidc')
            self.assertEqual(backup.call_args_list,[unittest.mock.call('resolve'),unittest.mock.call('keycloak')])
            ups=[c.args for c in compose.call_args_list if 'up' in c.args]
            self.assertEqual([c[-1] for c in ups],['api','web'])
            self.assertTrue(all(c[0]=='oidc' and '--force-recreate' in c for c in ups))
            verify.assert_called_once_with('oidc')

    def test_failure_never_automatically_enables_bootstrap(self):
        with patch.object(auth_mode,'verify_system_trust'),patch.object(auth_mode.identity,'operator'),patch.object(auth_mode.identity,'backup_restore'),patch.object(auth_mode,'compose') as compose,patch.object(auth_mode,'verify_mode',side_effect=ValueError('failed')):
            self.assertEqual(auth_mode.main(['oidc','--run']),1)
            self.assertTrue(all(c.args[0]=='oidc' for c in compose.call_args_list))

    def test_recovery_does_not_depend_on_identity_or_system_trust(self):
        with patch.object(auth_mode,'verify_system_trust',side_effect=AssertionError()),patch.object(auth_mode.identity,'operator',side_effect=AssertionError()),patch.object(auth_mode.identity,'backup_restore'),patch.object(auth_mode,'compose') as compose,patch.object(auth_mode,'verify_mode'):
            auth_mode.execute('bootstrap')
            self.assertTrue(all(c.args[0]=='bootstrap' for c in compose.call_args_list))

    def test_overlay_has_exclusive_mode_and_fixed_http_redirect(self):
        text=(auth_mode.identity.ROOT/'compose.oidc.yaml').read_text()
        self.assertIn("RESOLVE_AUTH_MODE: oidc",text)
        self.assertIn("RESOLVE_BOOTSTRAP_ENABLED: 'false'",text)
        config=(auth_mode.identity.ROOT/'infra/nginx-oidc.conf').read_text()
        self.assertIn('return 308 https://localhost:8443/;',config)
        self.assertNotIn('$host',config.split('return 308')[0])
        self.assertNotIn('$request_uri',config)

if __name__=='__main__':unittest.main()
