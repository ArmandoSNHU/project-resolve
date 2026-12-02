import tempfile
from pathlib import Path
from unittest.mock import patch
import unittest
import customers

class CustomerTests(unittest.TestCase):
    def test_every_action_is_dry_run_without_secret_reads(self):
        with patch.object(customers,'execute',side_effect=AssertionError('side effect')):
            for action in ('setup','provision','disable','enable'):
                self.assertEqual(customers.main([action,'harbor','--name','Harbor Logistics']),0)

    def test_setup_preserves_password_and_rejects_changed_request(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(customers,'ROOT',Path(folder)):
            data={'tenant_id':'harbor','display_name':'Harbor Logistics','timezone':'UTC','default_severity':'S3'}
            customers.setup(data);path=customers.folder('harbor')/'manifest.json';before=path.read_bytes()
            customers.setup(data);self.assertEqual(path.read_bytes(),before)
            with self.assertRaises(ValueError):customers.setup({**data,'display_name':'Changed'})
            self.assertEqual(path.read_bytes(),before)

    def test_invalid_tenant_never_creates_directory(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(customers,'ROOT',Path(folder)):
            with self.assertRaises(ValueError):customers.folder('../outside')
            self.assertEqual(list(Path(folder).iterdir()),[])

    def test_identity_creation_survives_database_failure_without_password_reset(self):
        import importlib.util,json,sys,types
        from unittest.mock import MagicMock
        users=[];creates=[]
        class Client:
            def login_service(self):pass
            def request(self,path,method='GET',data=None):
                if method=='POST':
                    creates.append(data)
                    users.append({'id':'synthetic-subject','username':data['username'],'enabled':True,'attributes':data['attributes']})
                return users
        fake_db=MagicMock();fake_db.connect.return_value.__enter__.return_value.execute.return_value.fetchone.return_value=('resolve',)
        module_path=Path(__file__).resolve().parents[1]/'infra/customer_operator.py'
        spec=importlib.util.spec_from_file_location('customer_operator_test',module_path);module=importlib.util.module_from_spec(spec)
        data={'request':{'tenant_id':'harbor','display_name':'Synthetic Harbor','timezone':'UTC','default_severity':'S3'},'username':'harbor-admin','password':'a'*64}
        with patch.dict(sys.modules,{'psycopg':fake_db,'identity_operator':types.SimpleNamespace(Client=Client,ensure_profile=lambda c:None)}),patch.dict('os.environ',{'ADMIN_DATABASE_URL':'synthetic-test-only'}):
            spec.loader.exec_module(module)
            with patch.object(module.Path,'read_text',return_value=json.dumps(data)),patch.object(module,'provision',side_effect=[ValueError('synthetic database outage'),{'created':True}]):
                with self.assertRaises(ValueError):module.run('provision')
                self.assertTrue(module.run('provision')['created'])
        self.assertEqual(len(creates),1)
        self.assertEqual(creates[0]['credentials'][0]['value'],data['password'])
