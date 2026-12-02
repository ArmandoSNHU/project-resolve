import copy
import unittest
from test_operator_service import module

class KeyRotationTests(unittest.TestCase):
    def test_fixture_conflict_does_not_mutate(self):
        m=module()
        for overrides in [{'providerId':'rsa'}, {'parentId':'other'}, {'config':{'algorithm':['HS256']}}]:
            fixture={**m.rotation_config('realm','old-key','old-provider'), 'id':'fixture', **overrides}
            with self.assertRaises(ValueError):m.validate_rotation(fixture,'realm')

    def test_priority_change_preserves_all_other_configuration(self):
        m=module();fixture={**m.rotation_config('realm','old-key','old-provider'),'id':'fixture'}
        fixture['config']['privateKey']=['**********']
        before=copy.deepcopy(fixture)
        updated=m.rotation_priority(fixture,200)
        self.assertEqual(updated['config']['priority'],['200'])
        updated['config']['priority']=before['config']['priority']
        self.assertEqual(updated,before);self.assertEqual(fixture,before)

    def test_priority_is_bounded_and_reset_is_passive(self):
        m=module();fixture=m.rotation_config('realm','old-key','old-provider')
        self.assertEqual(fixture['config']['priority'],['-100'])
        self.assertEqual(fixture['config']['enabled'],['true'])
        for priority in [True, 2147483647, -101]:
            with self.assertRaises(ValueError):m.rotation_priority(fixture,priority)

    def test_reset_restores_original_and_retains_fixture(self):
        m=module();fake=RotationClient(m)
        result=m.rotate_keys(fake,'reset')
        self.assertTrue(result['baseline_restored'])
        self.assertEqual(fake.fixture['config']['priority'],['-100'])
        self.assertEqual(fake.methods,['PUT'])

    def test_activation_checks_existing_original_and_changes_only_fixture(self):
        m=module();fake=RotationClient(m);fake.fixture['config']['priority']=['-100']
        result=m.rotate_keys(fake,'activate')
        self.assertTrue(result['fixture_active']);self.assertEqual(fake.methods,['PUT'])
        fake=RotationClient(m);fake.original=False
        with self.assertRaises(ValueError):m.rotate_keys(fake,'activate')
        self.assertEqual(fake.methods,[])

    def test_reset_refuses_unowned_fixture(self):
        m=module();fake=RotationClient(m);fake.fixture['providerId']='rsa'
        with self.assertRaises(ValueError):m.rotate_keys(fake,'reset')
        self.assertEqual(fake.methods,[])

    def test_key_regeneration_is_detected(self):
        m=module();fake=RotationClient(m);original=fake.request
        def request(path,method='GET',data=None):
            result=original(path,method,data)
            if path.endswith('/keys') and fake.methods:
                result['keys'][0]['kid']='replacement'
                result['active']['RS256']='replacement'
            return result
        fake.request=request
        with self.assertRaises(ValueError):m.rotate_keys(fake,'activate')

    def test_dry_runs_do_not_backup_or_connect(self):
        import identity
        from unittest.mock import patch
        with patch.object(identity,'backup_restore',side_effect=AssertionError('backup')), patch.object(identity,'operator',side_effect=AssertionError('connect')):
            for action in ['prepare','activate','reset','status']:
                self.assertEqual(identity.main(['rotation-'+action]),0)

    def test_supported_provider_config_does_not_require_custom_fields(self):
        m=module();fixture=m.rotation_config('realm','old-key','old-provider')
        fixture['config']={k:v for k,v in fixture['config'].items() if not k.startswith('resolve.')}
        m.validate_rotation(fixture,'realm')

    def test_missing_and_conflicting_metadata_block_mutation(self):
        m=module()
        for attrs in [{}, {'resolve.rotation.version':'other'}]:
            for action in ['activate','reset']:
                fake=RotationClient(m);original=fake.request
                def request(path,method='GET',data=None):
                    if path.endswith('/resolve'):return {'id':'realm','attributes':attrs}
                    return original(path,method,data)
                fake.request=request
                with self.assertRaises(ValueError):m.rotate_keys(fake,action)
                self.assertEqual(fake.methods,[])

    def test_prepare_reconciles_only_resting_fixture_and_preserves_attributes(self):
        m=module();fake=RotationClient(m);fake.fixture['config']['priority']=['-100']
        original=fake.request;attrs={'existing':'preserved'}
        def request(path,method='GET',data=None):
            if path.endswith('/resolve'):
                if method=='PUT':attrs.clear();attrs.update(data['attributes'])
                return {'id':'realm','attributes':dict(attrs)}
            return original(path,method,data)
        fake.request=request
        self.assertTrue(m.rotate_keys(fake,'prepare')['baseline_restored'])
        self.assertEqual(attrs['existing'],'preserved')
        self.assertEqual(attrs['resolve.rotation.fixture'],'fixture')
        attrs.clear();fake.fixture['config']['priority']=['200']
        with self.assertRaises(ValueError):m.rotate_keys(fake,'prepare')
        self.assertEqual(attrs,{})

class RotationClient:
    def __init__(self,m):
        self.m=m;self.methods=[];self.original=True
        self.fixture={**m.rotation_config('realm','old-key','old-provider'),'id':'fixture'}
        self.fixture['config']['priority']=['200']
    def request(self,path,method='GET',data=None):
        if method!='GET':
            self.methods.append(method)
            if method=='PUT':self.fixture=data
            return None
        if path.endswith('/resolve'):return {'id':'realm','attributes':{'resolve.rotation.version':'v1','resolve.rotation.original.kid':'old-key','resolve.rotation.original.provider':'old-provider','resolve.rotation.fixture':'fixture'}}
        if path.endswith('/keys'):
            active=int(self.fixture['config']['priority'][0])>100
            keys=[{'kid':'new-key','providerId':'fixture','algorithm':'RS256','type':'RSA'}]
            if self.original:keys.append({'kid':'old-key','providerId':'old-provider','algorithm':'RS256','type':'RSA'})
            return {'active':{'RS256':'new-key' if active else 'old-key'},'keys':keys}
        if '/components?' in path:
            return [self.fixture,{'id':'old-provider','config':{'priority':['100']}}]
        raise AssertionError('Unexpected request')
