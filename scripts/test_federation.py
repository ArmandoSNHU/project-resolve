import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import federation

class FederationTests(unittest.TestCase):
    def test_dry_run_no_secret_reads_or_processes(self):
        with patch.object(federation,'setup',side_effect=AssertionError('mutation')),patch.object(federation,'compose',side_effect=AssertionError('process')):
            self.assertEqual(federation.main(['setup']),0)

    def test_secret_setup_is_stable_and_partial_material_refused(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(federation,'ROOT',Path(folder)):
            federation.setup()
            path=Path(folder)/'secrets/federation/credentials.json';before=path.read_bytes()
            federation.setup();self.assertEqual(path.read_bytes(),before)
            path.write_text('{}')
            with self.assertRaises(ValueError):federation.setup()
            self.assertEqual(path.read_text(),'{}')

    def test_seed_has_signed_exact_client_no_bootstrap_administrator(self):
        seed=federation.realm_seed({'user_password':'fixture-only-password'},'public-cert')
        self.assertFalse(seed['registrationAllowed'])
        self.assertEqual(len(seed['users']),1)
        client=seed['clients'][0]
        self.assertEqual(client['protocol'],'saml')
        self.assertEqual(client['redirectUris'],['https://localhost:8443/auth/realms/resolve/broker/enterprise-saml/endpoint'])
        for name in ['saml.server.signature','saml.assertion.signature','saml.client.signature']:
            self.assertEqual(client['attributes'][name],'true')
        self.assertEqual(client['attributes']['saml.signature.algorithm'],'RSA_SHA256')
        self.assertEqual(client['attributes']['saml_single_logout_service_url_post'],client['redirectUris'][0])

    def test_compose_uses_only_explicit_project_and_overlay(self):
        command=federation.command('config','--quiet')
        self.assertIn('project-resolve',command)
        self.assertIn(str(federation.ROOT/'compose.federation.yaml'),command)

    def test_metadata_requires_exact_issuer_sso_and_signing_certificate(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('federation_operator',federation.ROOT/'infra/federation_operator.py')
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        valid=b'<EntityDescriptor xmlns="urn:oasis:names:tc:SAML:2.0:metadata" entityID="https://localhost:8443/idp/realms/enterprise"><IDPSSODescriptor><KeyDescriptor use="signing"><KeyInfo xmlns="http://www.w3.org/2000/09/xmldsig#"><X509Data><X509Certificate>public-certificate</X509Certificate></X509Data></KeyInfo></KeyDescriptor><SingleSignOnService Binding="urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST" Location="https://localhost:8443/idp/realms/enterprise/protocol/saml"/></IDPSSODescriptor></EntityDescriptor>'
        self.assertEqual(m.metadata(valid)['certificate'],'public-certificate')
        for invalid in [valid.replace(b'localhost:8443',b'wrong.example'),b'<!DOCTYPE x>'+valid,valid.replace(b'public-certificate',b'')]:
            with self.assertRaises(ValueError):m.metadata(invalid)

    def test_newline_in_existing_secret_is_refused(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(federation,'ROOT',Path(folder)):
            federation.setup();path=Path(folder)/'secrets/federation/credentials.json'
            value=json.loads(path.read_text());value['db_password']='a'*63+'\n';path.write_text(json.dumps(value))
            with self.assertRaises(ValueError):federation.credentials()

    def test_gateway_probe_checks_metadata_and_private_denials(self):
        good=b'<EntityDescriptor xmlns="urn:oasis:names:tc:SAML:2.0:metadata" entityID="https://localhost:8443/idp/realms/enterprise" />'
        def request(path,**kwargs):
            return (200,{},good) if path.endswith('/protocol/saml/descriptor') else (404,{},b'')
        with patch.object(federation,'gateway_request',side_effect=request):
            result=federation.verify_gateway()
            self.assertGreaterEqual(result['denied_paths'],8)
        with patch.object(federation,'gateway_request',return_value=(200,{},good)):
            with self.assertRaises(ValueError):federation.verify_gateway()

    def test_gateway_probe_rejects_wrong_entity_and_oversize_body(self):
        for raw in [b'<EntityDescriptor entityID="wrong"/>',b'x'*1048577]:
            with patch.object(federation,'gateway_request',return_value=(200,{},raw)):
                with self.assertRaises(ValueError):federation.verify_gateway()

    def test_all_mutating_commands_default_to_dry_run(self):
        from contextlib import ExitStack,redirect_stdout
        import io
        with ExitStack() as stack:
            for name in ('setup','seed','compose','operator','repair_logout'):
                stack.enter_context(patch.object(federation,name,side_effect=AssertionError('side effect')))
            stack.enter_context(patch.object(federation.identity,'backup_restore',side_effect=AssertionError('backup mutation')))
            with redirect_stdout(io.StringIO()):
                for action in ('setup','seed','start','broker','drill-prepare','drill-mismatch','drill-reset','repair-logout','finish-repair'):
                    self.assertEqual(federation.main([action]),0)

    def test_recovery_preserves_passwords_and_restarts_after_bootstrap_failure(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(federation,'ROOT',Path(folder)):
            federation.setup()
            seed=federation.realm_seed(federation.credentials(),'public-certificate')
            del seed['clients'][0]['attributes']['saml_single_logout_service_url_post']
            seedpath=federation.folder()/'enterprise-realm.json';seedpath.write_text(json.dumps(seed))
            before=(federation.folder()/'credentials.json').read_bytes();calls=[]
            def compose(*args):
                calls.append(args)
                if 'bootstrap-admin' in args:
                    self.assertIn('--env-from-file',args)
                    self.assertNotIn('--env-file',args)
                    raise ValueError('simulated bootstrap failure')
                return b''
            with patch.object(federation,'compose',side_effect=compose),patch.object(federation,'operator',return_value={'status':'ok'}),patch.object(federation.identity,'backup_restore',return_value={}):
                with self.assertRaises(ValueError):federation.repair_logout()
            self.assertEqual(calls[-1],('start','federation'))
            self.assertEqual((federation.folder()/'credentials.json').read_bytes(),before)
            self.assertEqual(json.loads(seedpath.read_text()),seed)
