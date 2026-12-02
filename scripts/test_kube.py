import base64
import copy
import unittest
from unittest.mock import patch
import kube


def config():
    encoded=lambda value:base64.b64encode(value).decode()
    return {'apiVersion':'v1','kind':'Config','preferences':{},'current-context':'kind-project-resolve',
        'clusters':[{'name':'kind-project-resolve','cluster':{'server':'https://127.0.0.1:16443','certificate-authority-data':encoded(b'public-ca')}}],
        'users':[{'name':'kind-project-resolve','user':{'client-certificate-data':encoded(b'certificate'),'client-key-data':encoded(b'private-fixture')}}],
        'contexts':[{'name':'kind-project-resolve','context':{'cluster':'kind-project-resolve','user':'kind-project-resolve'}}]}


class KubeTests(unittest.TestCase):
    def test_dry_run_does_not_read_config_or_start_tools(self):
        with patch.object(kube,'create',side_effect=AssertionError('mutation')),patch.object(kube,'verify',side_effect=AssertionError('contact')):
            for action in ('create','verify','restart'):
                self.assertEqual(kube.main([action]),0)

    def test_valid_config_has_exact_identity(self):
        self.assertEqual(kube.validate_config(config()),__import__('hashlib').sha256(b'public-ca').hexdigest())

    def test_foreign_server_context_or_extra_cluster_refused(self):
        values=[]
        value=config();value['clusters'][0]['cluster']['server']='https://remote.invalid:16443';values.append(value)
        value=config();value['current-context']='other';values.append(value)
        value=config();value['clusters'].append(copy.deepcopy(value['clusters'][0]));values.append(value)
        value=config();value['contexts'][0]['context']['namespace']='other';values.append(value)
        for value in values:
            with self.assertRaises(ValueError):kube.validate_config(value)

    def test_plugins_file_credentials_proxy_and_insecure_tls_refused(self):
        for target,key,value in [('user','exec',{'command':'external'}),('user','auth-provider',{'name':'external'}),('user','token','fixture'),('user','client-key','C:/private/key'),('cluster','proxy-url','http://remote.invalid'),('cluster','insecure-skip-tls-verify',True)]:
            data=config();data['users' if target=='user' else 'clusters'][0][target][key]=value
            with self.assertRaises(ValueError):kube.validate_config(data)

    def test_node_guard_refuses_foreign_id_public_bind_or_network(self):
        state={'node_id':'owned-id','image_id':'owned-image'}
        node={'Id':'owned-id','Image':'owned-image','Name':'/project-resolve-control-plane','State':{'Running':True},'Config':{'Labels':{'io.x-k8s.kind.cluster':'project-resolve','io.x-k8s.kind.role':'control-plane'}},'HostConfig':{'PortBindings':{'6443/tcp':[{'HostIp':'127.0.0.1','HostPort':'16443'}]}},'NetworkSettings':{'Networks':{'project-resolve-kubernetes':{}}}}
        kube.validate_node(node,state)
        for mutate in [lambda n:n.update(Id='foreign'),lambda n:n['HostConfig']['PortBindings']['6443/tcp'][0].update(HostIp='0.0.0.0'),lambda n:n['NetworkSettings']['Networks'].update(shared={}),lambda n:n['Config']['Labels'].update({'io.x-k8s.kind.cluster':'other'})]:
            bad=copy.deepcopy(node);mutate(bad)
            with self.assertRaises(ValueError):kube.validate_node(bad,state)

    def test_guard_refuses_config_before_api_contact(self):
        import json
        from types import SimpleNamespace
        value=config();value['users'][0]['user']['exec']={'command':'unrelated'}
        calls=[]
        def local_config(*args,**kwargs):
            calls.append(args)
            if args[0]!='config':raise AssertionError('API contacted before validation')
            return json.dumps(value).encode()
        with patch.object(kube,'owned',return_value={}),patch.object(kube,'network_check'),patch.object(kube,'inspect_node',return_value={}),patch.object(kube,'validate_node'),patch.object(kube,'kubeconfig',return_value=SimpleNamespace(stat=lambda:SimpleNamespace(st_size=1024))),patch.object(kube,'raw_kubectl',side_effect=local_config):
            with self.assertRaises(ValueError):kube.guard()
        self.assertEqual(len(calls),1)

    def test_ca_mismatch_refused_before_api_contact(self):
        import json
        from types import SimpleNamespace
        with patch.object(kube,'owned',return_value={'node_id':'owned','ca_sha256':'wrong'}),patch.object(kube,'network_check'),patch.object(kube,'inspect_node',return_value={}),patch.object(kube,'validate_node'),patch.object(kube,'kubeconfig',return_value=SimpleNamespace(stat=lambda:SimpleNamespace(st_size=1024))),patch.object(kube,'raw_kubectl',return_value=json.dumps(config()).encode()) as calls,patch.object(kube,'docker',return_value=b'public-ca'):
            with self.assertRaises(ValueError):kube.guard()
        self.assertEqual(calls.call_count,1)

    def test_partial_creation_does_not_adopt_replaced_cluster_identity(self):
        state={'phase':'creating','ca_sha256':'known-ca','system_uid':'known-uid'}
        before=dict(state)
        with self.assertRaises(ValueError):kube.record_identity(state,'known-ca','replacement-uid')
        self.assertEqual(state,before)
        with self.assertRaises(ValueError):kube.record_identity(state,'replacement-ca','known-uid')
        self.assertEqual(state,before)
        self.assertEqual(kube.record_identity({},'known-ca','known-uid')['system_uid'],'known-uid')
