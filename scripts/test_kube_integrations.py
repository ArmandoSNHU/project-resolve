import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import kube_integrations as upgrade

class KubernetesIntegrationTests(unittest.TestCase):
 def test_server_omitted_false_mount_default_is_equivalent(self):
  desired=next(x for x in upgrade.kube_app.resources.manifests('resolve-api:k1-new','resolve-web:k1-new') if x['kind']=='Deployment' and x['metadata']['name']=='web')
  current=copy.deepcopy(desired);current['metadata'].update({'uid':'saved','resourceVersion':'12'})
  container=current['spec']['template']['spec']['containers'][0];container['image']='resolve-web:k1-old'
  for mount in container['volumeMounts']:
   if mount.get('readOnly') is False:del mount['readOnly']
  self.assertEqual(len(upgrade.image_patch(desired,current,'saved',{'resolve-web:k1-old':'old','resolve-web:k1-new':'new'})),4)

 def test_default_is_dry_and_does_not_read_credentials(self):
  with patch.object(upgrade,'deploy',side_effect=AssertionError('mutation')):
   self.assertEqual(upgrade.main(['deploy']),0)

 def test_version_gate_precedes_any_cluster_action(self):
  with patch.object(upgrade,'schema_compatible',side_effect=ValueError('unsupported')),patch.object(upgrade.kube_app,'guard',side_effect=AssertionError('cluster action')):
   with self.assertRaises(ValueError):upgrade.deploy()

 def test_new_resources_do_not_replace_initializer_or_existing_secrets(self):
  items=upgrade.manifests('resolve-api:k1-fixture')
  names={(x['kind'],x['metadata']['name']) for x in items}
  self.assertIn(('Job','migrate-v10'),names);self.assertNotIn(('Job','initialize-v1'),names)
  self.assertNotIn(('StatefulSet','postgres'),names)
  for item in items:
   upgrade.kube_app.resources.validate(item)
   if item['kind']=='Service':self.assertEqual(item['spec']['type'],'ClusterIP')
   if item['kind']=='Deployment':
    pod=item['spec']['template']['spec'];self.assertFalse(pod['automountServiceAccountToken'])
    self.assertTrue(pod['containers'][0]['securityContext']['readOnlyRootFilesystem'])
    self.assertEqual(pod['securityContext']['runAsUser'],10001)

 def test_seed_is_stable_and_partial_config_never_overwritten(self):
  with tempfile.TemporaryDirectory() as folder,patch.object(upgrade,'ROOT',Path(folder)):
   upgrade.setup(['northstar','cedar']);path=upgrade.folder();before={p.name:p.read_bytes() for p in path.iterdir()}
   upgrade.setup(['northstar','cedar']);self.assertEqual(before,{p.name:p.read_bytes() for p in path.iterdir()})
   (path/'receiver.json').write_text('{}')
   with self.assertRaises(ValueError):upgrade.setup(['northstar','cedar'])
   self.assertEqual((path/'receiver.json').read_text(),'{}')

 def test_only_schema_six_or_ten_and_successful_owned_initializer_are_accepted(self):
  good={'metadata':{'uid':'saved'},'status':{'succeeded':1}}
  upgrade.validate_baseline(6,good,'saved');upgrade.validate_baseline(10,good,'saved')
  for version,item,uid in [(9,good,'saved'),(6,good,'other'),(6,{'metadata':{'uid':'saved'},'status':{}},'saved')]:
   with self.assertRaises(ValueError):upgrade.validate_baseline(version,item,uid)

 def test_only_new_immutable_config_secrets_are_created(self):
  with tempfile.TemporaryDirectory() as folder,patch.object(upgrade,'ROOT',Path(folder)):
   upgrade.setup(['northstar']);items=upgrade.secret_objects()
   self.assertEqual({x['metadata']['name'] for x in items},{'webhook-worker-v1','webhook-receiver-v1'})
   for item in items:self.assertTrue(item['immutable']);self.assertEqual(set(item['data']),{'config.json'})

 def test_projected_configuration_uses_readonly_file_mounts_for_strict_loader(self):
  for item in upgrade.manifests('resolve-api:k1-fixture'):
   if item['kind'] not in ('Deployment','Job'):continue
   mounts=item['spec']['template']['spec']['containers'][0]['volumeMounts']
   configs=[mount for mount in mounts if mount['name'] in ('config','configs')]
   self.assertTrue(configs)
   for mount in configs:self.assertTrue(mount['readOnly']);self.assertTrue(mount['subPath'].endswith('.json'))

 def test_image_ownership_fix_is_conditional_and_only_replaces_owned_image(self):
  desired=next(x for x in upgrade.kube_app.resources.manifests('resolve-api:k1-new','resolve-web:k1-new') if x['kind']=='Deployment' and x['metadata']['name']=='api')
  current=copy.deepcopy(desired);current['metadata'].update({'uid':'saved','resourceVersion':'12'});current['spec']['template']['spec']['containers'][0]['image']='resolve-api:k1-old'
  current['metadata']['managedFields']=[{'manager':'kubectl-create','fieldsV1':{'f:spec':{'f:template':{'f:spec':{'f:containers':{'k:{"name":"api"}':{'f:image':{}}}}}}}}]
  patch=upgrade.image_patch(desired,current,'saved',{'resolve-api:k1-old':'id-old','resolve-api:k1-new':'id-new'})
  self.assertEqual([x['op'] for x in patch],['test','test','test','replace'])
  self.assertEqual(patch[-1]['path'],'/spec/template/spec/containers/0/image')
  images={'resolve-api:k1-old':'id-old','resolve-api:k1-new':'id-new'}
  for uid,known in [('other',images),('saved',{'resolve-api:k1-new':'id-new'})]:
   with self.assertRaises(ValueError):upgrade.image_patch(desired,current,uid,known)
  changed=copy.deepcopy(desired);changed['spec']['template']['spec']['containers'][0]['env'][0]['name']='UNREVIEWED'
  with self.assertRaises(ValueError):upgrade.image_patch(changed,current,'saved',images)
  current['metadata']['managedFields'][0]['manager']='unrelated-controller'
  with self.assertRaises(ValueError):upgrade.image_patch(desired,current,'saved',images)
