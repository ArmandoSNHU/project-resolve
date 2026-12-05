import unittest
from unittest.mock import patch
import kube_forward

class ForwardTests(unittest.TestCase):
    def setUp(self):
        self.image_patch=patch.object(kube_forward,'process_image',return_value=kube_forward.command()[0])
        self.image_patch.start();self.addCleanup(self.image_patch.stop)

    def test_unknown_process_image_preserves_record(self):
        with patch.object(kube_forward,'running',return_value=True),patch.object(kube_forward,'process_image',side_effect=ValueError('access denied')):
            with self.assertRaises(ValueError):kube_forward.forward_running({'pid':123})

    def test_reused_pid_is_archived_without_touching_unrelated_process(self):
        import tempfile,json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder,patch.object(kube_forward.kube_seed,'ROOT',Path(folder)),patch.object(kube_forward.kube_app,'guard'),patch.object(kube_forward,'running',return_value=True),patch.object(kube_forward,'process_image',return_value='C:/unrelated/python.exe',create=True),patch.object(kube_forward,'available'),patch.object(kube_forward,'start',return_value={'started':True}),patch.object(kube_forward,'verify',side_effect=OSError('not forwarded')),patch.object(kube_forward.time,'sleep'):
            directory=kube_forward.kube_seed.folder();directory.mkdir(parents=True)
            (directory/'forward.json').write_text(json.dumps({'pid':123,'command':kube_forward.command()}))
            self.assertEqual(kube_forward.recover(),{'started':True})
            self.assertEqual(len(list(directory.glob('forward-*.json'))),1)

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

    def test_live_process_recovery_refuses_without_touching_records(self):
        import tempfile,json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder,patch.object(kube_forward.kube_seed,'ROOT',Path(folder)),patch.object(kube_forward.kube_app,'guard'),patch.object(kube_forward,'running',return_value=True),patch.object(kube_forward,'verify',side_effect=OSError('unavailable')),patch.object(kube_forward.time,'sleep'):
            directory=kube_forward.kube_seed.folder();directory.mkdir(parents=True)
            record=directory/'forward.json';record.write_text(json.dumps({'pid':123,'command':kube_forward.command()}));before=record.read_bytes()
            with self.assertRaises(ValueError):kube_forward.recover()
            self.assertEqual(before,record.read_bytes())

    def test_exited_process_recovery_archives_records_then_starts(self):
        import tempfile,json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder,patch.object(kube_forward.kube_seed,'ROOT',Path(folder)),patch.object(kube_forward.kube_app,'guard'),patch.object(kube_forward,'running',return_value=False),patch.object(kube_forward,'available'),patch.object(kube_forward,'start',return_value={'started':True}) as start:
            directory=kube_forward.kube_seed.folder();directory.mkdir(parents=True)
            (directory/'forward.json').write_text(json.dumps({'pid':123,'command':kube_forward.command()}));(directory/'forward.log').write_text('retained')
            self.assertEqual(kube_forward.recover(),{'started':True})
            self.assertFalse((directory/'forward.json').exists());self.assertEqual(len(list(directory.glob('forward-*.json'))),1)
            self.assertEqual(len(list(directory.glob('forward-*.log'))),1);start.assert_called_once()

    def test_healthy_owned_forward_is_reused(self):
        import tempfile,json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder,patch.object(kube_forward.kube_seed,'ROOT',Path(folder)),patch.object(kube_forward.kube_app,'guard'),patch.object(kube_forward,'running',return_value=True),patch.object(kube_forward,'verify',return_value={'trusted_gateway_ready':True}):
            directory=kube_forward.kube_seed.folder();directory.mkdir(parents=True)
            record=directory/'forward.json';record.write_text(json.dumps({'pid':123,'command':kube_forward.command()}));before=record.read_bytes()
            self.assertEqual(kube_forward.recover(),{'trusted_gateway_ready':True})
            self.assertEqual(record.read_bytes(),before)
