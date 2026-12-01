"""Behavioral checks run under Linux as a non-root user; network clients are stubs."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


class LinuxChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.calls = self.directory / 'calls'
        stubs = ROOT / 'test-stubs'
        self.env = dict(os.environ, CALLS=str(self.calls), PATH=f'{stubs}:/usr/bin:/bin')
        for name in ('getent', 'nc', 'curl'):
            selected = subprocess.check_output(['/bin/bash', '-c', f'command -v {name}'],
                                               env=self.env, text=True).strip()
            self.assertEqual(selected, str(stubs / name), 'Refuse accidental real network calls')

    def run_script(self, *args, script='diagnose.sh'):
        return subprocess.run(['/bin/bash', str(ROOT / script), *args], env=self.env,
                              capture_output=True, text=True, timeout=40)

    def test_dry_run_has_fixed_targets_and_no_network(self):
        result = self.run_script('--dry-run')
        self.assertEqual(result.returncode, 0, result.stderr)
        for target in ('api:8000', 'postgres:5432', 'redis:6379'):
            self.assertIn(target, result.stdout)
        self.assertFalse(self.calls.exists())

    def test_invalid_arguments_refused_before_network(self):
        for args in [('http://example.com',), ('run', 'extra'), ('--dry-run', 'extra')]:
            with self.subTest(args=args):
                self.assertEqual(self.run_script(*args).returncode, 2)
        self.assertFalse(self.calls.exists())

    def test_tools_probe_does_not_contact_services(self):
        result = self.run_script('--check-tools')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('capabilities=ready', result.stdout)
        self.assertFalse(self.calls.exists())

    def test_success_reports_seven_checks_and_fixed_destinations(self):
        result = self.run_script('run')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('checks=7 failures=0', result.stdout)
        self.assertIn('vantage=linux-tools:data', result.stdout)
        calls = self.calls.read_text()
        self.assertIn('api:8000/health/ready', calls)
        self.assertIn('--noproxy *', calls)

    def test_dns_failure_is_nonzero_and_other_checks_continue(self):
        self.env['FAIL_TOOL'] = 'getent'
        result = self.run_script('run')
        self.assertEqual(result.returncode, 1)
        self.assertIn('checks=7 failures=3', result.stdout)
        self.assertIn('check=http', result.stdout)

    def test_tcp_failure_is_nonzero(self):
        self.env['FAIL_TOOL'] = 'nc'
        result = self.run_script('run')
        self.assertEqual(result.returncode, 1)
        self.assertIn('checks=7 failures=3', result.stdout)

    def test_http_redirect_and_unavailable_are_not_healthy(self):
        for code in ('301', '503', '000'):
            with self.subTest(code=code):
                self.env['HTTP_CODE'] = code
                result = self.run_script('run')
                self.assertEqual(result.returncode, 1)
                self.assertIn('check=http target=api:8000 status=FAIL', result.stdout)

    def test_network_client_error_is_not_healthy(self):
        self.env['FAIL_TOOL'] = 'curl'
        self.assertEqual(self.run_script('run').returncode, 1)

    def test_permissions_dry_run(self):
        result = self.run_script('--dry-run', script='permissions.sh')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('disposable', result.stdout)

    def test_permissions_real_failure_repair_and_cleanup(self):
        self.assertNotEqual(os.getuid(), 0, 'Permission tests must run non-root')
        before = set(Path('/tmp').glob('resolve-permissions.*'))
        result = self.run_script('run', script='permissions.sh')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('unreadable=confirmed', result.stdout)
        self.assertIn('repair=verified mode=600', result.stdout)
        self.assertEqual(before, set(Path('/tmp').glob('resolve-permissions.*')))


if __name__ == '__main__':
    unittest.main(verbosity=2)
