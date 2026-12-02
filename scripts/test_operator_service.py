import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import identity

def module():
    spec=importlib.util.spec_from_file_location('identity_operator',identity.ROOT/'infra/identity_operator.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

class OperatorServiceTests(unittest.TestCase):
    def test_service_setup_preserves_secret_and_state(self):
        with tempfile.TemporaryDirectory(dir=identity.ROOT/'artifacts') as tmp,patch.object(identity,'ROOT',Path(tmp)):
            identity.setup()
            self.assertTrue((Path(tmp)/'secrets/identity/service.json').is_file())
            identity.setup_service()
            file=Path(tmp)/'secrets/identity/service.json';before=file.read_bytes()
            identity.setup_service();self.assertEqual(file.read_bytes(),before)
            identity.mark_service(active=True);self.assertEqual(identity.read_service()['secret'],__import__('json').loads(before)['secret'])
            file.write_text('{}')
            with self.assertRaises(ValueError):identity.setup_service()
            self.assertEqual(file.read_text(),'{}')

    def test_active_service_failure_never_falls_back(self):
        m=module();c=m.Client()
        with patch.object(m,'service_settings',return_value={'active':True}),patch.object(c,'login_service',side_effect=ValueError('failed')),patch.object(c,'login_bootstrap') as old:
            with self.assertRaises(ValueError):c.login()
            old.assert_not_called()

    def test_service_client_contract_has_no_user_grants(self):
        m=module();c=m.service_client_config()
        self.assertFalse(c['publicClient']);self.assertTrue(c['serviceAccountsEnabled'])
        for flag in ('standardFlowEnabled','directAccessGrantsEnabled','implicitFlowEnabled'):self.assertFalse(c[flag])
        self.assertEqual(c['redirectUris'],[])
        self.assertEqual(c['clientId'],'resolve-operator')

    def test_retirement_service_failure_prevents_bootstrap_mutation(self):
        m=module()
        with patch.object(m,'verify_service',side_effect=ValueError('no service')),patch.object(m.Client,'login_bootstrap') as old:
            with self.assertRaises(ValueError):m.retire_bootstrap()
            old.assert_not_called()

    def test_default_service_dry_runs_do_not_create_files(self):
        with patch.object(identity,'setup_service',side_effect=AssertionError('mutation')),patch.object(identity,'operator',side_effect=AssertionError('process')):
            self.assertEqual(identity.main(['operator-setup']),0)
            self.assertEqual(identity.main(['retire-bootstrap']),0)

class AdminScopeTests(unittest.TestCase):
    def test_required_admin_scope_is_added_only_when_missing(self):
        m=module()
        class Client:
            def __init__(self):self.writes=[];self.attached=[]
            def request(self,path,method='GET',data=None):
                if method=='PUT':self.writes.append(path);self.attached=[{'id':'scope-id','name':'kc-admin-api'}];return
                if path.endswith('/client-scopes'):return [{'id':'scope-id','name':'kc-admin-api'}]
                return self.attached
        c=Client();m.ensure_admin_scope(c,'operator-id');m.ensure_admin_scope(c,'operator-id')
        self.assertEqual(c.writes,['/admin/realms/resolve/clients/operator-id/default-client-scopes/scope-id'])

    def test_master_401_counts_as_denial_only_after_valid_resolve_access(self):
        m=module();from urllib.error import HTTPError
        c=unittest.mock.Mock()
        c.request.side_effect=[m.realm_config(),HTTPError('internal',401,'denied',{},None)]
        with patch.object(m,'Client',return_value=c),patch.object(m,'assert_service_claims',create=True):self.assertTrue(m.verify_service()['master_access_denied'])
        c.request.side_effect=HTTPError('internal',401,'denied',{},None)
        with patch.object(m,'Client',return_value=c):
            with self.assertRaises(HTTPError):m.verify_service()

class RetirementRecoveryTests(unittest.TestCase):
    def test_read_only_claims_do_not_allow_retirement(self):
        import base64,json
        m=module()
        payload={'iss':m.ISSUER,'azp':'resolve-operator','scope':'kc-admin-api','resource_access':{'realm-management':{'roles':['view-realm']}}}
        token='x.'+base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip('=')+'.x'
        with self.assertRaises(ValueError):m.assert_service_claims(token)
        c=unittest.mock.Mock();c.token=token;c.request.return_value=m.realm_config()
        with patch.object(m,'Client',return_value=c):
            with self.assertRaises(ValueError):m.retire_bootstrap()
        c.login_bootstrap.assert_not_called()

    def test_post_disable_failure_can_be_explicitly_reconciled(self):
        from urllib.error import HTTPError
        m=module();c=unittest.mock.Mock()
        c.request.side_effect=[[{'id':'old-id','username':'old-admin'}],None]
        checks={'status':'ok','service_operator':True}
        with patch.object(m,'Client',return_value=c),patch.object(m,'service_settings',return_value={'retired':False}),patch.dict(m.os.environ,{'KC_BOOTSTRAP_ADMIN_USERNAME':'old-admin'}),patch.object(m,'verify_service',side_effect=[checks,ValueError('post-disable verification failed')]),patch.object(m,'bootstrap_rejected'):
            with self.assertRaises(ValueError):m.retire_bootstrap()
        self.assertEqual(c.request.call_args_list[-1].args[1],'PUT')
        self.assertFalse(c.request.call_args_list[-1].args[2]['enabled'])
        c.reset_mock();c.login_bootstrap.side_effect=HTTPError('internal',401,'disabled',{},None)
        with patch.object(m,'Client',return_value=c),patch.object(m,'verify_service',return_value=checks):
            result=m.reconcile_retirement()
        self.assertTrue(result['bootstrap_credentials_rejected'])
        self.assertFalse(result['disabled_state_verified'])
        c.request.assert_not_called()

class BootstrapRuntimeTests(unittest.TestCase):
    def test_oidc_runtime_clears_bootstrap_environment(self):
        text=(identity.ROOT/'compose.oidc.yaml').read_text()
        self.assertIn("KC_BOOTSTRAP_ADMIN_USERNAME: null",text)
        self.assertIn("KC_BOOTSTRAP_ADMIN_PASSWORD: null",text)

if __name__=='__main__':unittest.main()
