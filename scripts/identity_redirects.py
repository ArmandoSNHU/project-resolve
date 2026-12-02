"""Local read-only OIDC negative probes; never follow redirects or send credentials."""
import argparse
import http.client
import json
import ssl
import urllib.parse

ORIGIN = 'https://localhost:8443'


def request(params):
    conn = http.client.HTTPSConnection('localhost', 8443, context=ssl.create_default_context(), timeout=10)
    try:
        conn.request('GET', '/auth/realms/resolve/protocol/openid-connect/auth?' + urllib.parse.urlencode(params))
        response = conn.getresponse()
        return response.status, dict(response.getheaders()), response.read(1024 * 1024)
    finally:
        conn.close()


def validate_rejection(status, headers, body, pkce):
    if status == 400 and not headers.get('Location') and b'kc-form-login' not in body:
        if b'Invalid parameter' in body or b'invalid_request' in body:
            return
    if pkce and status == 302:
        parsed = urllib.parse.urlsplit(headers.get('Location', ''))
        query = urllib.parse.parse_qs(parsed.query)
        if (parsed.scheme == 'https' and parsed.netloc == 'localhost:8443' and parsed.path == '/'
                and not parsed.fragment and query.get('error') == ['invalid_request']
                and query.get('state') == ['resolve-negative-probe'] and 'code' not in query):
            return
    raise ValueError('OIDC negative response did not match rejection contract')


def verify():
    base = {'client_id':'resolve-web', 'redirect_uri':ORIGIN+'/', 'response_type':'code',
            'scope':'openid', 'code_challenge':'a'*43, 'code_challenge_method':'S256', 'state':'resolve-negative-probe'}
    status, headers, body = request(base)
    if status != 200 or headers.get('Location') or b'kc-form-login' not in body:
        raise ValueError('Valid authorization baseline unavailable')
    cases = []
    for uri in ['https://invalid.example/', 'http://localhost:8443/', ORIGIN+'/unregistered', 'https://localhost:8443.invalid.example/']:
        cases.append(({**base, 'redirect_uri':uri}, False))
    missing = dict(base)
    missing.pop('code_challenge'); missing.pop('code_challenge_method')
    cases.extend([(missing, True), ({**base, 'code_challenge_method':'plain'}, True)])
    for params, pkce in cases:
        validate_rejection(*request(params), pkce)
    return {'valid_login_baseline':True, 'rejected_cases':len(cases), 'redirects_followed':False, 'credentials_sent':False, 'system_tls_trust':True}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--run', action='store_true'); mode.add_argument('--dry-run', action='store_true')
    args = parser.parse_args(argv)
    if not args.run:
        print(json.dumps({'dry_run':True, 'target':ORIGIN, 'cases':6})); return 0
    try:
        print(json.dumps(verify())); return 0
    except Exception:
        print('OIDC negative verification failed; response details withheld.'); return 1


if __name__ == '__main__':
    raise SystemExit(main())
