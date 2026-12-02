import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import MagicMock,patch

class InitializationTests(unittest.TestCase):
    def module(self):
        spec=importlib.util.spec_from_file_location('kube_initialize_test',Path(__file__).resolve().parents[1]/'infra/kube_initialize.py')
        module=importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules,{'psycopg':MagicMock(),'identity_operator':MagicMock(),'resolve.migrate':MagicMock()}):spec.loader.exec_module(module)
        return module

    def test_existing_disabled_or_changed_membership_is_never_overwritten(self):
        module=self.module();conn=MagicMock()
        conn.execute.return_value.fetchone.return_value=('customer_admin',False)
        with self.assertRaises(ValueError):module.memberships(conn)
        self.assertFalse(any('INSERT' in str(c) for c in conn.execute.call_args_list))

    def test_only_five_assigned_fixtures_are_seeded(self):
        module=self.module();conn=MagicMock();conn.execute.return_value.fetchone.return_value=None
        module.memberships(conn)
        inserts=[c for c in conn.execute.call_args_list if 'INSERT' in str(c)]
        self.assertEqual(len(inserts),5)
        self.assertTrue(all(c.args[1][0]=='https://localhost:9443/auth/realms/resolve' for c in inserts))

    def test_repeat_matching_memberships_do_not_write(self):
        module=self.module();conn=MagicMock()
        conn.execute.return_value.fetchone.side_effect=[('customer_admin',True),('customer_member',True),('customer_admin',True),('customer_member',True),('support_engineer',True)]
        module.memberships(conn)
        self.assertFalse(any('INSERT' in str(c) for c in conn.execute.call_args_list))
