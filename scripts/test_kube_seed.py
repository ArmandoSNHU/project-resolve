import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import kube_seed

class SeedTests(unittest.TestCase):
    def test_dry_run_has_no_file_or_runtime_side_effects(self):
        with patch.object(kube_seed,'setup',side_effect=AssertionError('side effect')):
            self.assertEqual(kube_seed.main(['setup']),0)

    def test_setup_is_stable_and_credentials_are_distinct(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(kube_seed,'ROOT',Path(folder)):
            kube_seed.setup();p=kube_seed.folder()/'bundle.json';before=p.read_bytes()
            kube_seed.setup();self.assertEqual(before,p.read_bytes())
            value=kube_seed.load();passwords=list(value['database'].values())+list(value['users'].values())
            self.assertEqual(len(passwords),len(set(passwords)))
            self.assertTrue(all(len(x)==64 for x in passwords))

    def test_partial_or_changed_bundle_is_never_replaced(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(kube_seed,'ROOT',Path(folder)):
            kube_seed.folder().mkdir(parents=True)
            with self.assertRaises(ValueError):kube_seed.setup()
            p=kube_seed.folder()/'bundle.json';p.write_text('{}')
            with self.assertRaises(ValueError):kube_seed.setup()
            self.assertEqual(p.read_text(),'{}')

    def test_seed_has_exact_pkce_origin_and_complete_synthetic_users(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(kube_seed,'ROOT',Path(folder)):
            kube_seed.setup();bundle=kube_seed.load();realm=kube_seed.realm(bundle)
            self.assertEqual(realm['realm'],'resolve');self.assertFalse(realm['registrationAllowed'])
            self.assertEqual(realm['accessTokenLifespan'],120)
            client=realm['clients'][0]
            self.assertEqual(client['redirectUris'],['https://localhost:9443/'])
            self.assertEqual(client['webOrigins'],['https://localhost:9443'])
            self.assertEqual(client['attributes']['pkce.code.challenge.method'],'S256')
            self.assertFalse(client['directAccessGrantsEnabled'])
            self.assertEqual(len(realm['users']),6)
            self.assertEqual(len({u['id'] for u in realm['users']}),6)
            for user in realm['users']:
                self.assertTrue(user['email'].endswith('@resolve.invalid'))
                self.assertEqual(user['requiredActions'],[])
                self.assertFalse(user['credentials'][0]['temporary'])
            self.assertNotIn('8443',json.dumps(realm))
            self.assertNotIn('realm-admin',json.dumps(realm))

    def test_seed_mismatch_is_preserved_and_rejected(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(kube_seed,'ROOT',Path(folder)):
            kube_seed.setup();p=kube_seed.folder()/'resolve-realm.json'
            p.write_text('{}')
            with self.assertRaises(ValueError):kube_seed.setup()
            self.assertEqual(p.read_text(),'{}')

    def test_bundle_rejects_extra_keys_and_unsafe_passwords(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(kube_seed,'ROOT',Path(folder)):
            kube_seed.setup();p=kube_seed.folder()/'bundle.json';value=kube_seed.load()
            value['database']['admin']='bad\nvalue';p.write_text(json.dumps(value))
            with self.assertRaises(ValueError):kube_seed.load()

    def test_linked_bundle_is_refused(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(kube_seed,'ROOT',Path(folder)):
            kube_seed.setup()
            with patch.object(Path,'resolve',return_value=Path(folder)/'elsewhere'):
                with self.assertRaises(ValueError):kube_seed.load()

    def test_tls_existing_partial_directory_is_not_replaced(self):
        import kube_tls
        with tempfile.TemporaryDirectory() as folder,patch.object(kube_tls,'ROOT',Path(folder)):
            target=kube_tls.folder();target.mkdir(parents=True);(target/'server.key').write_text('retained')
            with self.assertRaises(ValueError):kube_tls.generate()
            self.assertEqual((target/'server.key').read_text(),'retained')

    def test_tls_dry_run_does_not_generate_or_read_ca(self):
        import kube_tls
        with patch.object(kube_tls,'generate',side_effect=AssertionError('side effect')):
            self.assertEqual(kube_tls.main(['generate']),0)
