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
