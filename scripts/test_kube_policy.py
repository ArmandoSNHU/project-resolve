import copy,contextlib,io,json,subprocess,unittest
from unittest.mock import patch
import kube_policy as policy
import kube_resources as resources
import kube

class NamespacePolicyTests(unittest.TestCase):
 def test_quota_fixed_scope_and_no_drift(self):
  item=policy.quota();resources.validate(item)
  for key,value in [('pods','200'),('requests.cpu','30')]:
   bad=copy.deepcopy(item);bad['spec']['hard'][key]=value
   with self.assertRaises(ValueError):resources.validate(bad)
  current=copy.deepcopy(item);current['metadata']['uid']='saved'
  with self.assertRaises(ValueError):resources.validate_existing(item,current,None)

 def test_namespace_contract_pins_restricted_version(self):
  expected=kube.namespace_manifest()
  self.assertEqual(json.loads((kube.ROOT/'infra/kubernetes/namespace.json').read_text()),expected)
  for mode in ('enforce','warn','audit'):
   self.assertEqual(expected['metadata']['labels']['pod-security.kubernetes.io/'+mode],'restricted')
   self.assertEqual(expected['metadata']['labels']['pod-security.kubernetes.io/'+mode+'-version'],'v1.37')

 def test_current_pods_require_hardening_and_no_tokens(self):
  good=policy.fixture('allowed');policy.audit_pod(good)
  for mutation in [lambda p:p['spec'].update(hostNetwork=True),lambda p:p['spec'].update(automountServiceAccountToken=True),lambda p:p['spec']['securityContext'].update(runAsUser=0),lambda p:p['spec']['securityContext'].pop('seccompProfile'),lambda p:p['spec']['containers'][0]['securityContext'].update(privileged=True),lambda p:p['spec'].update(volumes=[{'name':'host','hostPath':{'path':'/'}}]),lambda p:p['spec'].update(initContainers=[{'name':'bad','securityContext':{}}])]:
   bad=copy.deepcopy(good);mutation(bad)
   with self.assertRaises(ValueError):policy.audit_pod(bad)

 def test_grandfathered_pods_cannot_hide_alternate_privileges(self):
  for mutate in [lambda p:p['spec'].update(volumes=[{'name':'remote','nfs':{'server':'private','path':'/'}}]),lambda p:p['spec']['containers'][0].update(ports=[{'containerPort':80,'hostPort':80}]),lambda p:p['spec']['containers'][0]['securityContext'].update(procMount='Unmasked')]:
   pod=policy.fixture('allowed');mutate(pod)
   with self.assertRaises(ValueError):policy.audit_pod(pod)

 def test_namespace_requires_existing_uid_and_refuses_recreation(self):
  current={'metadata':{'uid':'saved','resourceVersion':'12','labels':{'app.kubernetes.io/part-of':kube.NAME}}}
  kube.validate_namespace_current(current,{'namespace_uid':'saved'})
  for item,state in [(current,{}),(None,{'namespace_uid':'saved'}),(current,{'namespace_uid':'different'})]:
   with self.assertRaises(ValueError):kube.validate_namespace_current(item,state)
  kube.validate_namespace_current(None,{})

 def test_namespace_migration_rejects_server_warnings(self):
  with patch.object(kube.kube_tools,'execute_result',return_value=subprocess.CompletedProcess([],0,b'{}',b'Warning: existing pods violate PodSecurity')):
   with self.assertRaises(ValueError):kube.namespace_request('patch','namespace',kube.NAME,'--dry-run=server')

 def test_preview_does_not_contact_cluster(self):
  with patch.object(policy,'install',side_effect=AssertionError('mutation')),contextlib.redirect_stdout(io.StringIO()) as out:
   self.assertEqual(policy.main(['install']),0)
  self.assertTrue(json.loads(out.getvalue())['dry_run'])

 def test_admission_errors_must_identify_policy(self):
  for case,fragment in [('privileged','violates PodSecurity "restricted:v1.37": privileged'),('quota','exceeded quota: lab-budget, requested: requests.cpu=4')]:
   valid=subprocess.CompletedProcess([],1,b'',('Error from server (Forbidden): pods "policy-'+case+'" is forbidden: '+fragment).encode())
   self.assertTrue(policy.accepted_result(case,valid))
   self.assertFalse(policy.accepted_result(case,subprocess.CompletedProcess([],1,b'',b'connection refused')))
   self.assertFalse(policy.accepted_result(case,subprocess.CompletedProcess([],1,b'',b'Error from server (Forbidden): RBAC denied')))
  wrong=subprocess.CompletedProcess([],1,b'',b'Error from server (Forbidden): pods "policy-privileged" is forbidden: violates PodSecurity "restricted:v1.37": seccompProfile')
  self.assertFalse(policy.accepted_result('privileged',wrong))

 def test_all_fixtures_are_only_server_dry_run(self):
  with patch.object(policy.kube_app,'guard'),patch.object(policy,'invoke',return_value=subprocess.CompletedProcess([],0,b'pod/policy-allowed',b'')) as run:
   policy.admission('allowed')
  self.assertEqual(run.call_args.args[0],['create','--dry-run=server','-f','-','-o','name'])
  with self.assertRaises(ValueError):policy.fixture('arbitrary')

 def test_privileged_fixture_reaches_admission_not_schema_validation(self):
  security=policy.fixture('privileged')['spec']['containers'][0]['securityContext']
  self.assertTrue(security['privileged'])
  self.assertTrue(security['allowPrivilegeEscalation'])
