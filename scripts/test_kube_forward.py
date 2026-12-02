import unittest
from unittest.mock import patch
import kube_forward

class ForwardTests(unittest.TestCase):
    def test_default_never_launches(self):
        with patch.object(kube_forward,'start',side_effect=AssertionError('side effect')):
            self.assertEqual(kube_forward.main([]),0)

    def test_command_only_binds_loopback_and_owned_namespace(self):
        args=kube_forward.command()
        self.assertIn('--address=127.0.0.1',args)
        self.assertIn('service/web',args);self.assertIn('9443:8443',args)
        self.assertIn('--context=kind-project-resolve',args)
        self.assertIn('--namespace=project-resolve',args)

    def test_guard_failure_never_launches(self):
        with patch.object(kube_forward.kube_app,'guard',side_effect=ValueError('wrong cluster')),patch.object(kube_forward.subprocess,'Popen',side_effect=AssertionError('launch')):
            with self.assertRaises(ValueError):kube_forward.start()
