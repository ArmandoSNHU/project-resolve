import unittest
from unittest.mock import patch
import identity_redirects as probe

class RedirectTests(unittest.TestCase):
    def test_dry_run_does_not_connect(self):
        with patch.object(probe, 'request', side_effect=AssertionError('network')):
            self.assertEqual(probe.main([]), 0)

    def test_invalid_redirect_must_be_rejected_locally(self):
        for status, headers, body in [(302, {'Location':'https://invalid.example/'}, b''), (200, {}, b'kc-form-login'), (500, {}, b'error')]:
            with self.subTest(status=status), self.assertRaises(ValueError):
                probe.validate_rejection(status, headers, body, False)
        probe.validate_rejection(400, {}, b'Invalid parameter: redirect_uri', False)

    def test_pkce_error_must_target_exact_local_callback(self):
        for location in ['https://invalid.example/?error=invalid_request', 'https://localhost:8443/evil?error=invalid_request', 'https://localhost:8443/?code=unexpected', 'https://localhost:8443/?error=invalid_request&code=unexpected']:
            with self.subTest(location=location), self.assertRaises(ValueError):
                probe.validate_rejection(302, {'Location':location}, b'', True)
        probe.validate_rejection(302, {'Location':'https://localhost:8443/?error=invalid_request&state=resolve-negative-probe'}, b'', True)

    def test_probe_covers_redirect_and_pkce_variants(self):
        calls=[]
        def fake(params):
            calls.append(params)
            if len(calls)==1: return 200, {}, b'kc-form-login'
            if params['redirect_uri'] != probe.ORIGIN+'/': return 400, {}, b'Invalid parameter: redirect_uri'
            return 302, {'Location':probe.ORIGIN+'/?error=invalid_request&state=resolve-negative-probe'}, b''
        with patch.object(probe, 'request', side_effect=fake):
            self.assertEqual(probe.verify()['rejected_cases'], 6)
        self.assertEqual(len(calls),7)

    def test_broken_client_cannot_pass_negative_suite(self):
        with patch.object(probe, 'request', return_value=(400, {}, b'Invalid parameter: client_id')):
            with self.assertRaises(ValueError): probe.verify()
