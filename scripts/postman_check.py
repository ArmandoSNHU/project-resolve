"""Version-gated local Postman acceptance. No secrets in argv or retained reports."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import selection
import oidc_tooling

ROOT = Path(__file__).resolve().parents[1]
COLLECTION = ROOT / 'api/project-resolve.postman_collection.json'
VERSION = '1.96.0'
EXPECTED = 14
INTEGRATION_EXPECTED = 16


def validate_collection(data,integrations=False):
    if any(k in data.get('info', {}) for k in ('_postman_id', '_collection_link')):
        raise ValueError('Use an unlinked local collection')
    for variable in data.get('variable', []):
        if variable['key'] in ('token', 'cedar_token','integration_key') and variable.get('value'):
            raise ValueError('Collection tokens must be empty')
        if variable['key'] == 'base_url' and variable.get('value') != ('https://localhost:8443' if integrations else 'http://127.0.0.1:8088'):
            raise ValueError('Collection default must be loopback')
    allowed = {'/health/live', '/health/ready', '/api/v1/me', '/api/v1/services', '/api/v1/tickets', '/api/v1/tickets/{{ticket_id}}', '/api/v1/organization'}
    if integrations:allowed.update({'/api/v1/integration','/api/v1/api-keys','/api/v1/api-keys/{{integration_key_id}}'})
    items = data['item']
    if len(items) != (INTEGRATION_EXPECTED if integrations else EXPECTED):
        raise ValueError('Unexpected acceptance inventory')
    for item in items:
        request = item['request']
        if request['url'] not in {'{{base_url}}' + p for p in allowed}:
            raise ValueError('Request target outside approved local surface')
        if request['method'] not in (('GET','POST','DELETE') if integrations else ('GET', 'POST', 'PATCH', 'PUT')):
            raise ValueError('Unexpected method')
        scripts = '\n'.join('\n'.join(e['script']['exec']) for e in item.get('event', []))
        if 'pm.test(' not in scripts:
            raise ValueError('Every request needs assertions')
    # Guard obvious accidental external scripting, not a sandbox for malicious code.
    serialized = json.dumps(data)
    if re.search(r'pm\.(sendRequest|require|vault)|\brequire\s*\(', serialized):
        raise ValueError('External scripting capability not allowed')
    return len(items)


def child_environment(source):
    allowed = {'PATH', 'SYSTEMROOT', 'WINDIR', 'COMSPEC', 'PATHEXT', 'TEMP', 'TMP', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA', 'HOMEDRIVE', 'HOMEPATH', 'HOME'}
    return {k: v for k, v in source.items() if k.upper() in allowed}


def executable():
    if os.name == 'nt':
        shim = shutil.which('postman.cmd')
        if not shim:
            raise ValueError('Postman npm installation not found')
        path = Path(shim).parent / 'node_modules/postman-cli/node_modules/@postman/pm-bin-windows-x64/bin/postman.exe'
    else:
        found = shutil.which('postman')
        if not found:
            raise ValueError('Postman not found')
        path = Path(found)
    if not path.is_file():
        raise ValueError('Postman executable not found')
    return path


def command(binary, environment, report, oidc=False,integrations=False):
    collection=ROOT/'api/integrations.postman_collection.json' if integrations else COLLECTION
    return [str(binary), 'collection', 'run', str(collection), '--environment', str(environment),
            '--no-report-events', '--no-upload-headers', '--no-upload-request-bodies', '--no-upload-response-bodies',
            '--ignore-redirects', '--no-insecure-file-read', '--working-dir', str(ROOT),
            '--timeout', '120000', '--timeout-request', '12000', '--timeout-script', '5000',
            '--reporters', 'json', '--reporter-json-export', str(report)] + (['--ssl-extra-ca-certs', str(ROOT/'certs/resolve/ca.crt')] if oidc else [])


def read_secrets():
    if selection.read_mode()=='oidc':raise ValueError('Browser OIDC credentials required; no bootstrap fallback')
    values = dict(line.split('=', 1) for line in (ROOT / '.env').read_text(encoding='utf-8').splitlines() if line and not line.startswith('#'))
    port = int(values.get('RESOLVE_HTTP_PORT', '8088'))
    if not 1 <= port <= 65535:
        raise ValueError('Invalid loopback port')
    north, cedar = values['NORTHSTAR_TOKEN'], values['CEDAR_TOKEN']
    if min(len(north), len(cedar)) < 32 or north == cedar:
        raise ValueError('Invalid tenant token configuration')
    return {'base_url': f'http://127.0.0.1:{port}', 'token': north, 'cedar_token': cedar, 'auth_mode':'bootstrap'}


@contextmanager
def private_environment(directory, values):
    directory = directory.resolve()
    if not directory.is_relative_to(ROOT / 'artifacts'):
        raise ValueError('Private files must remain under project artifacts')
    path = directory / 'private-environment.json'
    created = False
    try:
        with path.open('x', encoding='utf-8') as target:
            created = True
            os.chmod(path, 0o600)
            json.dump({'name': 'Local transient credentials', 'values': [{'key': k, 'value': v, 'enabled': True} for k, v in values.items()]}, target)
        yield path
    finally:
        if created:
            path.unlink(missing_ok=True)


def summarize(raw, exit_code,expected=EXPECTED):
    try:
        run = raw['run']; summary = run['summary']
        requests = summary['executedRequests']; tests = summary['tests']
        numbers = [requests['executed'], requests['errors'], tests['executed'], tests['failed'], tests['passed'], tests['skipped'], summary['iterations']['executed'], summary['iterations']['errors'], summary['prerequestScripts']['errors'], summary['postresponseScripts']['errors']]
        if not all(type(n) is int and n >= 0 for n in numbers):
            raise ValueError('Invalid counts')
        passed = (exit_code == 0 and requests['executed'] == expected and tests['executed'] == expected
                  and tests['passed'] == expected and tests['failed'] == 0 and tests['skipped'] == 0
                  and requests['errors'] == 0 and summary['iterations']['executed'] == 1
                  and all(summary[k]['errors'] == 0 for k in ('iterations', 'prerequestScripts', 'postresponseScripts'))
                  and not run.get('runError'))
        return {'passed': passed, 'report_valid': True, 'exit_code': exit_code, 'requests': requests['executed'],
                'request_errors': requests['errors'], 'assertions': tests['executed'], 'failed_assertions': tests['failed'],
                'script_errors': summary['prerequestScripts']['errors'] + summary['postresponseScripts']['errors']}
    except (KeyError, TypeError, ValueError):
        return {'passed': False, 'report_valid': False, 'exit_code': exit_code}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--dry-run', action='store_true')
    action.add_argument('--check-tools', action='store_true')
    action.add_argument('--run', action='store_true')
    parser.add_argument('--oidc', action='store_true', help='Consume protected short-lived browser token handoff')
    parser.add_argument('--integrations',action='store_true',help='Run the OIDC-only scoped integration collection')
    args = parser.parse_args(argv)
    try:
        if args.run:
            (ROOT / 'artifacts/postman-summary.json').unlink(missing_ok=True)
        collection=ROOT/'api/integrations.postman_collection.json' if args.integrations else COLLECTION
        expected=INTEGRATION_EXPECTED if args.integrations else EXPECTED
        validate_collection(json.loads(collection.read_text(encoding='utf-8')),integrations=args.integrations)
        if args.run and args.integrations and not args.oidc:raise ValueError('Integration acceptance requires OIDC')
        if not args.run and not args.check_tools:
            print(f'DRY RUN: {expected} local requests; reporting disabled; '+('creates one synthetic ticket and two temporary scoped keys, revokes both; keys expire after300seconds' if args.integrations else 'creates one synthetic ticket and one same-value organization revision')+'; no secrets read or CLI started')
            return 0
        environment = child_environment(os.environ)
        binary = executable()
        result = subprocess.run([str(binary), '--version'], capture_output=True, text=True, timeout=15, env=environment)
        if result.returncode or result.stdout.strip() != VERSION:
            raise ValueError('CLI version mismatch')
        if args.check_tools:
            print(f'Postman CLI {VERSION} verified; collection validated; no lab credentials read')
            return 0
        if args.oidc and selection.read_mode()!='oidc':raise ValueError('OIDC mode required')
        values = oidc_tooling.consume() if args.oidc else read_secrets()
        artifacts = ROOT / 'artifacts'
        artifacts.mkdir(exist_ok=True)
        output = artifacts / 'postman-summary.json'
        output.unlink(missing_ok=True)  # Never leave an old passing report after a failed run.
        with tempfile.TemporaryDirectory(prefix='postman-', dir=artifacts) as work:
            directory = Path(work).resolve()
            if not directory.is_relative_to(artifacts.resolve()):
                raise ValueError('Unexpected temporary directory')
            raw_report = directory / 'raw.json'
            with private_environment(directory, values) as envfile:
                completed = subprocess.run(command(binary, envfile, raw_report, oidc=args.oidc,integrations=args.integrations), cwd=ROOT, env=environment,
                                           capture_output=True, text=True, timeout=150)
                raw = json.loads(raw_report.read_text(encoding='utf-8')) if raw_report.exists() else {}
                summary = summarize(raw, completed.returncode,expected=expected)
        summary.update(tool_version=VERSION, checked_at=datetime.now(timezone.utc).isoformat(),
                       collection_sha256=hashlib.sha256(collection.read_bytes()).hexdigest(),profile='integrations' if args.integrations else 'core')
        output.write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(summary))
        return 0 if summary['passed'] else 1
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        print('Postman verification failed; no raw output or credentials printed. Check CLI version, collection, .env and localhost readiness.')
        return 1
    finally:
        if args.run and args.oidc:
            try:oidc_tooling.discard()
            except (OSError,ValueError):
                print('Transient credential cleanup failed; inspect protected handoff.');return 1


if __name__ == '__main__':
    raise SystemExit(main())
