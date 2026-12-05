import contextlib,copy,io,json,subprocess,unittest
from unittest.mock import patch
import kube_rbac as rbac
import kube_resources as resources

class DiagnosticRbacTests(unittest.TestCase):
 def test_fixed_manifests_pass_scope_validation(self):
  items=rbac.manifests()
  self.assertEqual([i['kind'] for i in items],['ServiceAccount','Role','RoleBinding'])
  for item in items:resources.validate(item)
  self.assertFalse(items[0]['automountServiceAccountToken'])
  self.assertEqual(items[2]['subjects'],[{'kind':'ServiceAccount','name':'diagnostic-reader','namespace':'project-resolve'}])

 def test_rules_subjects_and_token_drift_refused(self):
  sa,role,binding=rbac.manifests()
  changes=[(sa,'automountServiceAccountToken',True),(sa,'secrets',[{'name':'token'}]),(role,'rules',[{'apiGroups':['*'],'resources':['*'],'verbs':['*']}]),(binding,'subjects',[{'kind':'Group','name':'system:authenticated'}]),(binding,'roleRef',{'apiGroup':'rbac.authorization.k8s.io','kind':'ClusterRole','name':'view'}),(role,'apiVersion','v1')]
  for original,key,value in changes:
   changed=copy.deepcopy(original);changed[key]=value
   with self.assertRaises(ValueError,msg=key):resources.validate(changed)

 def test_unknown_uid_cannot_be_adopted(self):
  item=rbac.manifests()[1];current=copy.deepcopy(item);current['metadata']['uid']='owned'
  with self.assertRaises(ValueError):resources.validate_existing(item,current,None)
  resources.validate_existing(item,current,'owned')

 def test_preview_has_no_cluster_access(self):
  with patch.object(rbac,'install',side_effect=AssertionError('mutation')),patch.object(rbac,'verify',side_effect=AssertionError('network')),contextlib.redirect_stdout(io.StringIO()) as out:
   self.assertEqual(rbac.main(['install']),0)
  self.assertTrue(json.loads(out.getvalue())['dry_run'])

 def test_denials_require_explicit_forbidden_identity_resource(self):
  valid=f'Error from server (Forbidden): secrets is forbidden: User "{rbac.PRINCIPAL}" cannot list resource "secrets" in API group "" in the namespace "project-resolve"'.encode()
  self.assertTrue(rbac.denied(subprocess.CompletedProcess([],1,b'',valid),'secrets','list','project-resolve'))
  for result in [subprocess.CompletedProcess([],0,b'',valid),subprocess.CompletedProcess([],1,b'',b'connection refused'),subprocess.CompletedProcess([],1,b'',valid.replace(b'secrets',b'pods'))]:
   self.assertFalse(rbac.denied(result,'secrets','list','project-resolve'))
  preliminary=valid.replace(b'secrets',b'deployments').replace(b'cannot list',b'cannot get')
  self.assertFalse(rbac.denied(subprocess.CompletedProcess([],1,b'',preliminary),'deployments','patch','project-resolve'))
  self.assertFalse(rbac.denied(subprocess.CompletedProcess([],1,b'',valid),'secrets','list','default'))

 def test_acceptance_commands_are_fixed_and_mutation_is_dry(self):
  cases=rbac.cases()
  self.assertEqual(len(cases),7)
  for case in cases:
   if case['args'][0]=='patch':self.assertIn('--dry-run=server',case['args'])
  self.assertEqual({c['expect'] for c in cases},{'allowed','forbidden','no'})
  for subresource in ('exec','portforward'):
   case=next(c for c in cases if c['name']==subresource+'_denied')
   self.assertEqual(case['args'],['auth','can-i','create','pods','--subresource='+subresource])

 def test_unexpected_transport_failure_fails_verification(self):
  with patch.object(rbac.kube_app,'guard'),patch.object(rbac,'guard_resources'),patch.object(rbac,'request',return_value=subprocess.CompletedProcess([],1,b'',b'connection refused')):
   with self.assertRaises(ValueError):rbac.verify()
