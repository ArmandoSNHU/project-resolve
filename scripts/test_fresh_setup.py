import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import lab

class FreshSetupTests(unittest.TestCase):
    def test_new_environment_does_not_enable_bootstrap(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(lab,'ROOT',Path(folder)),patch('sys.argv',['lab.py','setup']):
            lab.main()
            values=dict(line.split('=',1) for line in (Path(folder)/'.env').read_text().splitlines() if '=' in line and not line.startswith('#'))
            self.assertEqual(values['RESOLVE_BOOTSTRAP_ENABLED'],'false')
            self.assertTrue(all(len(values[k])>=32 for k in ['POSTGRES_PASSWORD','APP_DB_PASSWORD','NORTHSTAR_TOKEN','CEDAR_TOKEN']))

    def test_existing_environment_preserved_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(lab,'ROOT',Path(folder)),patch('sys.argv',['lab.py','setup']):
            file=Path(folder)/'.env';file.write_bytes(b'existing-private-material')
            lab.main();self.assertEqual(file.read_bytes(),b'existing-private-material')
