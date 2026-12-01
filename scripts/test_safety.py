import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('lab', ROOT / 'scripts/lab.py')
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)


class SafetyTests(unittest.TestCase):
    def test_compose_project_cannot_be_overridden(self):
        with patch.dict('os.environ', {'COMPOSE_PROJECT_NAME': 'unrelated'}), patch('subprocess.run') as run:
            lab.compose('stop', 'web')
        command = run.call_args.args[0]
        self.assertIn('--project-name', command)
        self.assertEqual(command[command.index('--project-name') + 1], 'project-resolve')

    def test_gateway_logs_exclude_request_query_and_referrer(self):
        config = (ROOT / 'infra/nginx.conf').read_text()
        self.assertIn('log_format resolve_safe', config)
        self.assertIn('access_log /dev/stdout resolve_safe;', config)
        for variable in ['$request ', '$request"', '$request_uri', '$args', '$http_referer', '$http_authorization']:
            self.assertNotIn(variable, config)


if __name__ == '__main__':
    unittest.main()
