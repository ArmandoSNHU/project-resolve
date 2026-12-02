import unittest
from unittest.mock import patch
import kube_backup

class BackupTests(unittest.TestCase):
    def test_dry_run_no_cluster_or_files(self):
        with patch.object(kube_backup,'backup_restore',side_effect=AssertionError('side effect')):
            self.assertEqual(kube_backup.main(['resolve']),0)

    def test_database_allowlist(self):
        for name in ['postgres','template1','resolve; DROP DATABASE resolve','other']:
            with self.assertRaises(ValueError):kube_backup.validate_database(name)

    def test_postgres_pod_owner_must_match(self):
        with self.assertRaises(ValueError):kube_backup.validate_pod({'metadata':{'ownerReferences':[{'uid':'other','kind':'StatefulSet','name':'postgres'}]}},'owned')
        kube_backup.validate_pod({'metadata':{'ownerReferences':[{'uid':'owned','kind':'StatefulSet','name':'postgres'}]}},'owned')

    def test_restore_name_is_bounded(self):
        with self.assertRaises(ValueError):kube_backup.validate_restore('resolve')
        with self.assertRaises(ValueError):kube_backup.validate_restore('resolve_k1_restore_bad;')
        kube_backup.validate_restore('resolve_k1_restore_'+'a'*16)

    def test_archive_copy_uses_relative_windows_safe_source(self):
        with patch.object(kube_backup,'guard'),patch.object(kube_backup.kube,'raw_kubectl') as call:
            kube_backup.copy_archive(kube_backup.ROOT/'backups/kubernetes/resolve-test.dump','/tmp/resolve-k1-test.dump')
            self.assertEqual(call.call_args.args[1],'backups/kubernetes/resolve-test.dump')
            self.assertNotIn(':',call.call_args.args[1])
