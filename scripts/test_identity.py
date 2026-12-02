import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import identity

class IdentityTests(unittest.TestCase):
    def test_default_dry_run_does_not_read_secrets_or_start_process(self):
        with patch.object(identity, 'setup', side_effect=AssertionError('write')), patch.object(identity.subprocess,'run',side_effect=AssertionError('process')):
            self.assertEqual(identity.main(['setup']),0)

    def test_setup_preserves_existing_and_refuses_partial(self):
        with tempfile.TemporaryDirectory(dir=identity.ROOT/'artifacts') as temp, patch.object(identity,'ROOT',Path(temp)):
            identity.setup()
            file=Path(temp)/'secrets/identity/runtime.env'; before=file.read_bytes()
            identity.setup()
            self.assertEqual(before,file.read_bytes())
            file.write_text('KC_DB_PASSWORD=partial')
            with self.assertRaises(ValueError):identity.setup()
            self.assertEqual(file.read_text(),'KC_DB_PASSWORD=partial')

    def test_linked_secret_path_rejected(self):
        with patch.object(identity.Path,'resolve',return_value=Path('Z:/elsewhere')):
            with self.assertRaises(ValueError):identity.secret_dir()

    def test_scoped_compose_and_environment(self):
        cmd=identity.command('config','--quiet')
        self.assertEqual(cmd[cmd.index('--project-name')+1],'project-resolve')
        self.assertIn('--host',cmd)
        self.assertIn(str(identity.ROOT/'compose.identity.yaml'),cmd)
        with patch.dict(identity.os.environ,{'DOCKER_HOST':'ssh://remote','COMPOSE_FILE':'other','HTTP_PROXY':'remote'}):
            env=identity.environment()
        for name in ['DOCKER_HOST','COMPOSE_FILE','HTTP_PROXY']:self.assertNotIn(name,env)

    def test_private_pinned_configuration(self):
        config=(identity.ROOT/'compose.identity.yaml').read_text()
        self.assertIn('keycloak:26.8.2@sha256:',config)
        self.assertNotIn('ports:',config)
        self.assertNotIn('docker.sock',config)
        self.assertIn('identity-data:',config)
        self.assertNotIn('start-dev',config)

    def test_backup_failure_prevents_service_mutation(self):
        with patch.object(identity.tls,'verify_files'), patch.object(identity,'compose') as compose, patch.object(identity,'backup_restore',side_effect=ValueError('failed')), patch.object(identity,'operator') as op:
            self.assertEqual(identity.main(['start','--run']),1)
            op.assert_not_called()
            self.assertEqual(compose.call_args_list[0].args,('config','--quiet'))
            self.assertEqual(compose.call_count,1)

    def test_failed_child_output_never_exposed(self):
        import io
        from contextlib import redirect_stdout
        from types import SimpleNamespace
        output=io.StringIO()
        with patch.object(identity.subprocess,'run',return_value=SimpleNamespace(returncode=1,stdout=b'credential-sentinel',stderr=b'credential-sentinel')),redirect_stdout(output):
            self.assertEqual(identity.main(['verify','--run']),1)
        self.assertNotIn('credential-sentinel',output.getvalue())

    def test_realm_and_client_contract(self):
        spec=importlib.util.spec_from_file_location('identity_operator',identity.ROOT/'infra/identity_operator.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        realm=module.realm_config();client=module.client_config()
        self.assertEqual(realm['realm'],'resolve')
        self.assertEqual(realm['accessTokenLifespan'],120)
        self.assertTrue(realm['revokeRefreshToken']);self.assertEqual(realm['refreshTokenMaxReuse'],0)
        self.assertFalse(realm['registrationAllowed'])
        self.assertTrue(client['publicClient']);self.assertTrue(client['standardFlowEnabled'])
        self.assertFalse(client['directAccessGrantsEnabled']);self.assertFalse(client['implicitFlowEnabled'])
        self.assertEqual(client['redirectUris'],['https://localhost:8443/'])
        self.assertEqual(client['webOrigins'],['https://localhost:8443'])
        self.assertEqual(client['attributes']['pkce.code.challenge.method'],'S256')
        self.assertEqual(client['protocolMappers'][0]['config']['included.custom.audience'],'resolve-api')

    def test_inherited_database_privileges_are_rejected(self):
        spec=importlib.util.spec_from_file_location('identity_operator',identity.ROOT/'infra/identity_operator.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        flags=(False,False,False,False,False,True)
        module.validate_role(flags,False)
        with self.assertRaises(ValueError):module.validate_role(flags,True)

    def test_user_credentials_preserved_and_incomplete_refused(self):
        with tempfile.TemporaryDirectory(dir=identity.ROOT/'artifacts') as temp,patch.object(identity,'ROOT',Path(temp)):
            identity.setup();identity.setup_users()
            file=Path(temp)/'secrets/identity/users.json';before=file.read_bytes()
            identity.setup_users();self.assertEqual(file.read_bytes(),before)
            file.write_text('{}')
            with self.assertRaises(ValueError):identity.setup_users()
            self.assertEqual(file.read_text(),'{}')

    def test_fixture_retry_does_not_reset_existing_password(self):
        spec=importlib.util.spec_from_file_location('identity_operator',identity.ROOT/'infra/identity_operator.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        user={'id':'fixed-subject','username':'northstar-admin','enabled':True,'attributes':{'resolve.fixture':['v1']}}
        class Client:
            def __init__(self):self.writes=0
            def request(self,path,method='GET',data=None):
                if method!='GET':self.writes+=1
                return [user]
        client=Client()
        self.assertEqual(module.ensure_user(client,'northstar-admin','unused-secret'),'fixed-subject')
        self.assertEqual(client.writes,0)
        user['attributes']={}
        with self.assertRaises(ValueError):module.ensure_user(client,'northstar-admin','unused-secret')

    def test_fixture_marker_is_managed_and_admin_only(self):
        spec=importlib.util.spec_from_file_location('identity_operator',identity.ROOT/'infra/identity_operator.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        config={'attributes':[],'unmanagedAttributePolicy':'DISABLED'}
        class Client:
            def request(self,path,method='GET',data=None):
                if method=='PUT':config.update(data)
                return config
        module.ensure_profile(Client())
        self.assertEqual(config['unmanagedAttributePolicy'],'DISABLED')
        self.assertEqual(config['attributes'][0]['permissions'],{'view':['admin'],'edit':['admin']})

    def test_existing_configuration_drift_is_rejected(self):
        spec=importlib.util.spec_from_file_location('identity_operator',identity.ROOT/'infra/identity_operator.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        module.check_contract({'enabled':True},{'enabled':True})
        with self.assertRaises(ValueError):module.check_contract({'enabled':False},{'enabled':True})

if __name__=='__main__':unittest.main()

class AudienceMigrationTests(unittest.TestCase):
    def test_known_legacy_mapper_is_corrected_without_other_changes(self):
        spec=importlib.util.spec_from_file_location('identity_operator',identity.ROOT/'infra/identity_operator.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        mapper={'id':'mapper-id','name':'resolve-api-audience','protocol':'openid-connect','protocolMapper':'oidc-audience-mapper','consentRequired':False,'config':{'included.client.audience':'resolve-api','id.token.claim':'false','access.token.claim':'true','userinfo.token.claim':'false'}}
        class Client:
            def __init__(self):self.writes=[]
            def request(self,path,method='GET',data=None):
                if method=='PUT':self.writes.append((path,data));return None
                return [{'id':'client-id','protocolMappers':[mapper]}]
        c=Client();module.repair_audience(c)
        self.assertEqual(len(c.writes),1)
        fixed=c.writes[0][1]
        self.assertEqual(fixed['id'],'mapper-id')
        self.assertNotIn('included.client.audience',fixed['config'])
        self.assertEqual(fixed['config']['included.custom.audience'],'resolve-api')
        mapper.update(fixed);c.writes=[];module.repair_audience(c);self.assertEqual(c.writes,[])
        mapper['config']['included.custom.audience']='unexpected'
        with self.assertRaises(ValueError):module.repair_audience(c)
        self.assertEqual(c.writes,[])
