import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import kube_tools

class KubeToolTests(unittest.TestCase):
    def test_dry_run_never_downloads_or_executes(self):
        with patch.object(kube_tools,'install',side_effect=AssertionError('download')),patch.object(kube_tools,'verify',side_effect=AssertionError('execution')):
            self.assertEqual(kube_tools.main([]),0)

    def test_verified_download_is_preserved_and_mismatch_refused(self):
        payload=b'synthetic binary fixture'
        with tempfile.TemporaryDirectory() as folder,patch.object(kube_tools,'ROOT',Path(folder)):
            pin={'url':'https://example.invalid/fixture','sha256':hashlib.sha256(payload).hexdigest()}
            with patch.object(kube_tools,'download',return_value=payload) as fetch:
                kube_tools.install_one('kind',pin);kube_tools.install_one('kind',pin)
                self.assertEqual(fetch.call_count,1)
            path=kube_tools.binary('kind');path.write_bytes(b'preserve unexpected existing file')
            with patch.object(kube_tools,'download',side_effect=AssertionError('must not overwrite')):
                with self.assertRaises(ValueError):kube_tools.install_one('kind',pin)
            self.assertEqual(path.read_bytes(),b'preserve unexpected existing file')

    def test_wrong_download_checksum_never_installs(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(kube_tools,'ROOT',Path(folder)),patch.object(kube_tools,'download',return_value=b'wrong'):
            with self.assertRaises(ValueError):kube_tools.install_one('kind',{'url':'https://example.invalid/fixture','sha256':'0'*64})
            self.assertFalse(kube_tools.binary('kind').exists())

    def test_unknown_binary_name_refused(self):
        with self.assertRaises(ValueError):kube_tools.binary('../other')

    def test_environment_cannot_select_remote_daemon_or_kubeconfig(self):
        with patch.dict('os.environ',{'DOCKER_HOST':'ssh://unrelated','DOCKER_CONTEXT':'remote','KUBECONFIG':'elsewhere','KIND_EXPERIMENTAL_DOCKER_NETWORK':'shared','HTTPS_PROXY':'http://proxy.invalid'}):
            env=kube_tools.environment()
        self.assertEqual(env['DOCKER_HOST'],'npipe:////./pipe/docker_engine')
        self.assertNotIn('DOCKER_CONTEXT',env)
        self.assertNotIn('HTTPS_PROXY',env)
        self.assertEqual(env['KUBECONFIG'],str(kube_tools.ROOT/'secrets/kubernetes/kubeconfig'))
        self.assertEqual(env['KIND_EXPERIMENTAL_DOCKER_NETWORK'],'project-resolve-kubernetes')

    def test_unverified_binary_never_executes(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(kube_tools,'ROOT',Path(folder)),patch.object(kube_tools,'pins',return_value={'kind':{'sha256':'0'*64}}),patch.object(kube_tools.subprocess,'run',side_effect=AssertionError('unverified execution')):
            path=kube_tools.binary('kind');path.parent.mkdir(parents=True);path.write_bytes(b'wrong')
            with self.assertRaises(ValueError):kube_tools.execute('kind','version')
