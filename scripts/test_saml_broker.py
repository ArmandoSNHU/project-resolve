import importlib.util
from pathlib import Path
import unittest

class BrokerTests(unittest.TestCase):
    def module(self):
        spec=importlib.util.spec_from_file_location('saml_broker',Path(__file__).resolve().parents[1]/'infra/saml_broker.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

    def test_signed_fixed_contract_no_implicit_memberships(self):
        m=self.module();value=m.broker_config('public-good')
        self.assertEqual(value['alias'],'enterprise-saml')
        self.assertFalse(value['trustEmail'])
        self.assertFalse(value['storeToken'])
        config=value['config']
        for name in ['validateSignature','wantAssertionsSigned','wantAuthnRequestsSigned','postBindingAuthnRequest','postBindingResponse']:
            self.assertEqual(config[name],'true')
        self.assertEqual(config['idpEntityId'],'https://localhost:8443/idp/realms/enterprise')
        self.assertEqual(config['singleSignOnServiceUrl'],config['idpEntityId']+'/protocol/saml')
        self.assertEqual(config['signingCertificate'],'public-good')
        self.assertEqual(config['useMetadataDescriptorUrl'],'false')
        self.assertEqual(config['signatureAlgorithm'],'RSA_SHA256')

    def test_existing_drift_is_refused_without_mutation(self):
        m=self.module();expected=m.broker_config('public-good')
        m.validate_broker(expected,'public-good')
        for key in ['validateSignature','idpEntityId','signingCertificate']:
            value=m.broker_config('public-good');value['config'][key]='wrong'
            with self.assertRaises(ValueError):m.validate_broker(value,'public-good')
        value=m.broker_config('public-good');value['trustEmail']=True
        with self.assertRaises(ValueError):m.validate_broker(value,'public-good')

    def test_link_contract_refuses_other_accounts(self):
        m=self.module()
        m.validate_links([{'identityProvider':'enterprise-saml','userId':'cedar-federated','userName':'cedar-federated'}])
        for value in [[],[{'identityProvider':'enterprise-saml','userId':'someone-else'}]]:
            with self.assertRaises(ValueError):m.validate_links(value)

    def test_drill_retains_recovery_and_never_disables_signature_checks(self):
        import copy
        m=self.module()
        class Fake:
            def __init__(self):self.realm={'attributes':{'unrelated':'keep'}};self.broker=m.broker_config('good');self.writes=0
            def request(self,path,method='GET',data=None):
                target='realm' if path=='/admin/realms/resolve' else 'broker'
                if method=='PUT':setattr(self,target,copy.deepcopy(data));self.writes+=1
                return copy.deepcopy(getattr(self,target))
        client=Fake()
        with self.assertRaises(ValueError):m.drill(client,'mismatch')
        self.assertEqual(client.writes,0)
        m.drill(client,'prepare','good','bad')
        m.drill(client,'mismatch')
        self.assertEqual(client.broker['config']['signingCertificate'],'bad')
        self.assertEqual(client.broker['config']['validateSignature'],'true')
        m.drill(client,'reset');m.drill(client,'reset')
        self.assertEqual(client.broker['config']['signingCertificate'],'good')
        self.assertEqual(client.realm['attributes']['unrelated'],'keep')
        client.broker['config']['signingCertificate']='unexpected'
        writes=client.writes
        with self.assertRaises(ValueError):m.drill(client,'reset')
        self.assertEqual(client.writes,writes)

    def test_logout_repair_is_narrow_and_refuses_foreign_endpoint(self):
        m=self.module()
        original={'clientId':m.SP,'protocol':'saml','enabled':True,'attributes':{'saml.client.signature':'true','saml.server.signature':'true','saml.assertion.signature':'true','unrelated':'preserve'}}
        result=m.logout_patch(original)
        self.assertEqual(result['attributes']['saml_single_logout_service_url_post'],m.SP+'/broker/enterprise-saml/endpoint')
        self.assertEqual(result['attributes']['unrelated'],'preserve')
        self.assertNotIn('saml_single_logout_service_url_post',original['attributes'])
        result['attributes']['saml_single_logout_service_url_post']='https://external.invalid/'
        with self.assertRaises(ValueError):m.logout_patch(result)
