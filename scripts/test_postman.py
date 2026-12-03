import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import postman_check as runner


class PostmanChecks(unittest.TestCase):
    def test_integration_profile_has_scoped_inventory_and_empty_credentials(self):
        data=json.loads((runner.ROOT/'api/integrations.postman_collection.json').read_text())
        self.assertEqual(runner.validate_collection(data,integrations=True),16)
        data['variable'].append({'key':'integration_key','value':'must-not-be-committed'})
        with self.assertRaises(ValueError):runner.validate_collection(data,integrations=True)

    def test_integration_summary_requires_its_exact_inventory(self):
        raw=self.report();summary=raw['run']['summary']
        summary['executedRequests']['executed']=16;summary['tests']['executed']=16;summary['tests']['passed']=16
        self.assertTrue(runner.summarize(raw,0,expected=16)['passed'])
        self.assertFalse(runner.summarize(raw,0)['passed'])

    def test_integration_run_refuses_bootstrap_without_reading_credentials(self):
        with patch.object(runner,'read_secrets',side_effect=AssertionError('secret read')),patch.object(runner.subprocess,'run',side_effect=AssertionError('CLI called')):
            self.assertEqual(runner.main(['--integrations','--run']),1)

    @classmethod
    def setUpClass(cls):
        (runner.ROOT/'artifacts').mkdir(exist_ok=True)

    def collection(self):
        return json.loads(runner.COLLECTION.read_text(encoding='utf-8'))

    def report(self):
        return {'run': {'summary': {'iterations':{'executed':1,'errors':0},'executedRequests': {'executed': 14, 'errors': 0}, 'tests': {'executed': 14, 'failed': 0, 'passed':14, 'skipped':0}, 'prerequestScripts':{'executed':0,'errors':0},'postresponseScripts':{'executed':14,'errors':0}}, 'executions': [{'Authorization': 'NEVER_EXPORT_THIS'}]}}

    def test_collection_is_local_and_every_request_has_assertions(self):
        self.assertEqual(runner.validate_collection(self.collection()), 14)

    def test_external_target_and_dynamic_network_scripts_refused(self):
        for field in ('url', 'script'):
            with self.subTest(field=field):
                data=self.collection()
                if field=='url': data['item'][0]['request']['url']='https://external.example/health/live'
                else: data['item'][0]['event']=[{'listen':'test','script':{'exec':["pm.sendRequest('https://external.example')"]}}]
                with self.assertRaises(ValueError):runner.validate_collection(data)

    def test_populated_collection_secret_refused(self):
        data=self.collection();data['variable'][1]['value']='secret'
        with self.assertRaises(ValueError):runner.validate_collection(data)

    def test_environment_excludes_cloud_keys_and_proxies(self):
        cleaned=runner.child_environment({'PATH':'tools','POSTMAN_API_KEY':'private','HTTPS_PROXY':'external','HTTP_PROXY':'external','NODE_OPTIONS':'--require=bad','NORTHSTAR_TOKEN':'private','SystemRoot':'C:/Windows'})
        self.assertNotIn('POSTMAN_API_KEY',cleaned)
        self.assertNotIn('HTTPS_PROXY',cleaned)
        self.assertNotIn('NODE_OPTIONS',cleaned)
        self.assertNotIn('NORTHSTAR_TOKEN',cleaned)
        self.assertEqual(cleaned['SystemRoot'],'C:/Windows')

    def test_command_never_contains_tokens_and_disables_reporting(self):
        args=runner.command(Path('postman.exe'),Path('environment.json'),Path('raw.json'))
        self.assertIn('--no-report-events',args)
        self.assertIn('--ignore-redirects',args)
        self.assertIn('--no-insecure-file-read',args)
        self.assertNotIn('--env-var',args)
        self.assertNotIn('--suppress-exit-code',args)

    def test_report_exports_only_counts(self):
        summary=runner.summarize(self.report(),0)
        self.assertTrue(summary['passed'])
        self.assertNotIn('NEVER_EXPORT_THIS',json.dumps(summary))
        self.assertEqual(summary['assertions'],14)

    def test_failures_exit_and_missing_assertions_cannot_pass(self):
        for mode in ('exit','assertions','failures','zero','malformed'):
            with self.subTest(mode=mode):
                raw=self.report();code=0
                if mode=='exit':code=1
                if mode=='assertions':raw['run']['summary']['tests']['failed']=1
                if mode=='failures':raw['run']['summary']['postresponseScripts']['errors']=1
                if mode=='zero':raw['run']['summary']['tests']['executed']=0
                if mode=='malformed':raw={}
                self.assertFalse(runner.summarize(raw,code)['passed'])

    def test_dry_run_never_reads_secrets_or_starts_cli(self):
        with patch.object(runner,'read_secrets',side_effect=AssertionError('secret read')),patch.object(runner.subprocess,'run',side_effect=AssertionError('CLI called')):
            self.assertEqual(runner.main(['--dry-run']),0)

    def test_secret_file_removed_after_failure(self):
        with tempfile.TemporaryDirectory(dir=runner.ROOT/'artifacts') as directory:
            root=Path(directory)
            with self.assertRaises(RuntimeError):
                with runner.private_environment(root,{'token':'synthetic','cedar_token':'synthetic2','base_url':'http://127.0.0.1:8088'}) as path:
                    self.assertTrue(path.exists())
                    raise RuntimeError('simulated process failure')
            self.assertEqual(list(root.iterdir()),[])

    def test_existing_private_file_is_preserved(self):
        with tempfile.TemporaryDirectory(dir=runner.ROOT/'artifacts') as directory:
            path=Path(directory)/'private-environment.json'
            path.write_text('existing',encoding='utf-8')
            with self.assertRaises(FileExistsError):
                with runner.private_environment(Path(directory),{}):pass
            self.assertTrue(path.exists())

    def test_preflight_failure_invalidates_previous_summary(self):
        with tempfile.TemporaryDirectory(dir=runner.ROOT/'artifacts') as directory:
            root=Path(directory);(root/'artifacts').mkdir()
            summary=root/'artifacts/postman-summary.json'
            summary.write_text('{"passed":true}',encoding='utf-8')
            with patch.object(runner,'ROOT',root),patch.object(runner,'validate_collection',side_effect=ValueError('invalid')):
                self.assertEqual(runner.main(['--run']),1)
            self.assertFalse(summary.exists())


if __name__=='__main__':unittest.main()
