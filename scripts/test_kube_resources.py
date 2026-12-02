import copy
import unittest
import kube_resources as resources

class ResourceTests(unittest.TestCase):
    def test_only_namespaced_clusterip_and_nonprivileged_workloads(self):
        items=resources.manifests('resolve-api:k1-test','resolve-web:k1-test')
        self.assertGreater(len(items),8)
        for item in items:
            resources.validate(item)
            self.assertEqual(item['metadata']['namespace'],'project-resolve')
            if item['kind']=='Service':self.assertEqual(item['spec']['type'],'ClusterIP')
            if item['kind'] in ('Deployment','StatefulSet','Job'):
                spec=item['spec']['template']['spec']
                self.assertFalse(spec['automountServiceAccountToken'])
                self.assertTrue(spec['securityContext']['runAsNonRoot'])
                self.assertFalse(spec.get('hostNetwork',False))
                for c in spec['containers']:
                    self.assertFalse(c['securityContext']['allowPrivilegeEscalation'])
                    self.assertEqual(c['securityContext']['capabilities']['drop'],['ALL'])
                    self.assertIn('limits',c['resources'])
                    self.assertIn('requests',c['resources'])
                self.assertFalse(any('hostPath' in v for v in spec.get('volumes',[])))

    def test_mutated_scope_and_exposure_refused(self):
        service=next(x for x in resources.manifests('resolve-api:k1-test','resolve-web:k1-test') if x['kind']=='Service')
        for section,key,value in [('metadata','namespace','default'),('metadata','name','unowned'),('spec','type','NodePort')]:
            changed=copy.deepcopy(service);changed[section][key]=value
            with self.assertRaises(ValueError):resources.validate(changed)

    def test_unknown_resource_is_not_adopted(self):
        desired=resources.manifests('resolve-api:k1-test','resolve-web:k1-test')[0]
        current=copy.deepcopy(desired);current['metadata']['uid']='existing'
        current['metadata']['labels']={}
        with self.assertRaises(ValueError):resources.validate_existing(desired,current,None)
        current=copy.deepcopy(desired);current['metadata']['uid']='existing'
        with self.assertRaises(ValueError):resources.validate_existing(desired,current,None)
        resources.validate_existing(desired,current,'existing')
        with self.assertRaises(ValueError):resources.validate_existing(desired,current,'other')

    def test_public_manifests_have_no_password_values(self):
        import json
        raw=json.dumps(resources.manifests('resolve-api:k1-test','resolve-web:k1-test'))
        self.assertNotIn('postgresql://resolve_app:',raw)
        self.assertNotIn('stringData',raw)
        self.assertNotIn('KC_BOOTSTRAP_ADMIN',raw)
        self.assertNotIn('hostPath',raw)

    def test_images_are_local_project_tags(self):
        with self.assertRaises(ValueError):resources.manifests('attacker/api:latest','resolve-web:k1-test')

    def test_nginx_has_fixed_cluster_origin_and_no_docker_dns(self):
        config=resources.nginx()
        self.assertIn('https://localhost:9443/',config)
        self.assertIn('listen 8443 ssl',config)
        self.assertNotIn('127.0.0.11',config)
        self.assertNotIn('federation_upstream',config)
        self.assertNotIn('localhost:8443',config)

    def test_initialize_job_is_bounded_and_waitable(self):
        job=resources.initializer('resolve-api:k1-test')
        resources.validate(job)
        self.assertEqual(job['spec']['backoffLimit'],0)
        self.assertEqual(job['spec']['activeDeadlineSeconds'],300)
        self.assertEqual(job['spec']['template']['spec']['restartPolicy'],'Never')
        self.assertEqual(job['spec']['template']['spec']['containers'][0]['command'],['python','/operator/kube_initialize.py'])

    def test_kustomize_base_matches_reviewed_resource_builder(self):
        import json
        expected=resources.manifests('resolve-api:k1-base','resolve-web:k1-base')+[resources.initializer('resolve-api:k1-base'),resources.initialization_code()]
        self.assertEqual(json.loads((resources.ROOT/'infra/kubernetes/base/workloads.json').read_text())['items'],expected)
        self.assertTrue((resources.ROOT/'kustomization.yaml').is_file())
        self.assertTrue((resources.ROOT/'infra/kubernetes/overlays/local/kustomization.yaml').is_file())
