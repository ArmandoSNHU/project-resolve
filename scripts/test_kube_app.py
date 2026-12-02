import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import kube_app

class ApplicationTests(unittest.TestCase):
    def test_default_is_dry_run(self):
        with patch.object(kube_app,'deploy',side_effect=AssertionError('side effect')):
            self.assertEqual(kube_app.main(['deploy']),0)

    def test_existing_secret_difference_is_refused(self):
        desired={'apiVersion':'v1','kind':'Secret','metadata':kube_app.resources.metadata('database'),'type':'Opaque','immutable':True,'data':{'admin':'synthetic'}}
        current=copy.deepcopy(desired);current['data']['admin']='changed'
        with self.assertRaises(ValueError):kube_app.same_secret(desired,current)
        kube_app.same_secret(desired,desired)

    def test_cluster_namespace_uid_must_match_before_resources(self):
        state={'namespace_uid':'owned'}
        with patch.object(kube_app.kube,'guard',return_value=(state,'ca')),patch.object(kube_app.kube,'raw_kubectl',return_value=b'{"metadata":{"uid":"other"}}'):
            with self.assertRaises(ValueError):kube_app.guard()

    def test_secret_objects_never_include_ca_private_key(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(kube_app.kube_seed,'ROOT',Path(folder)),patch.object(kube_app.kube_tls,'ROOT',Path(folder)):
            kube_app.kube_seed.setup();target=kube_app.kube_tls.folder();target.mkdir(parents=True)
            (target/'server.key').write_text('synthetic-leaf');(target/'server.crt').write_text('synthetic-cert')
            items=kube_app.secrets();self.assertEqual({x['metadata']['name'] for x in items},{'database','realm-seed','web-tls'})
            self.assertTrue(all(x['immutable'] for x in items))
            self.assertFalse(any('ca.key' in x['data'] for x in items))

    def test_apply_refuses_unrecorded_existing_resource(self):
        desired=kube_app.resources.manifests('resolve-api:k1-test','resolve-web:k1-test')[0]
        current=copy.deepcopy(desired);current['metadata']['uid']='unknown'
        import json
        with patch.object(kube_app,'guard'),patch.object(kube_app.kube,'raw_kubectl',return_value=json.dumps(current).encode()),patch.object(kube_app,'save',side_effect=AssertionError('must not save')):
            with self.assertRaises(ValueError):kube_app.apply(desired,{'resources':{}})

    def test_infrastructure_pull_uses_owned_node_and_exact_digest(self):
        with patch.object(kube_app,'guard') as guard,patch.object(kube_app.kube,'owned',return_value={'node_id':'owned-id'}),patch.object(kube_app.kube,'docker') as docker:
            kube_app.load_infrastructure()
            self.assertEqual(docker.call_count,3)
            self.assertTrue(all(c.args[:4]==('exec','owned-id','crictl','pull') for c in docker.call_args_list))
            self.assertEqual({c.args[4] for c in docker.call_args_list},set(kube_app.resources.IMAGES.values()))
            self.assertEqual(guard.call_count,3)

    def test_recorded_build_is_verified_without_rebuilding(self):
        with patch.object(kube_app.kube,'docker',return_value=b'[{"Id":"fixed"}]') as docker:
            self.assertEqual(kube_app.ensure_image('resolve-api:k1-test','backend/Dockerfile','base',{'images':{'resolve-api:k1-test':'fixed'}}),'fixed')
            self.assertEqual(docker.call_count,1)
            self.assertEqual(docker.call_args.args[:2],('image','inspect'))

    def test_changed_recorded_build_refuses_without_rebuild(self):
        with patch.object(kube_app.kube,'docker',return_value=b'[{"Id":"changed"}]') as docker:
            with self.assertRaises(ValueError):kube_app.ensure_image('resolve-api:k1-test','backend/Dockerfile','base',{'images':{'resolve-api:k1-test':'fixed'}})
            self.assertEqual(docker.call_count,1)

    def test_kustomize_stream_selects_recorded_local_images(self):
        import json
        items=kube_app.resources.manifests('resolve-api:k1-local','resolve-web:k1-local')+[kube_app.resources.initializer('resolve-api:k1-local'),kube_app.resources.initialization_code()]
        stream='\n'.join(json.dumps(x) for x in items).encode()
        with patch.object(kube_app,'guard'),patch.object(kube_app.kube,'raw_kubectl',return_value=stream):
            result=kube_app.render('resolve-api:k1-recorded','resolve-web:k1-recorded')
            self.assertEqual(len(result),14)
            api=next(x for x in result if x['kind']=='Deployment' and x['metadata']['name']=='api')
            self.assertEqual(api['spec']['template']['spec']['containers'][0]['image'],'resolve-api:k1-recorded')

    def test_new_schema_refuses_deployment_before_any_cluster_action(self):
        with patch.object(kube_app,'schema_compatible',side_effect=ValueError('versioned migration required')),patch.object(kube_app,'guard',side_effect=AssertionError('cluster action')):
            with self.assertRaises(ValueError):kube_app.deploy()
