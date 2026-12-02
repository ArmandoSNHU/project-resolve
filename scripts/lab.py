"""Project-scoped lifecycle helper. No volume deletion or unrelated Docker actions."""
import selection
import argparse
import json
import secrets
import socket
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def compose(*args):
    selection.guard_legacy(args)
    subprocess.run(['docker', 'compose', '--project-name', 'project-resolve', '--project-directory', str(ROOT), '-f', str(ROOT / 'compose.yaml'), *args], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['setup', 'preflight', 'start', 'stop', 'recover', 'test'])
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps({'project': 'project-resolve', 'root': str(ROOT), 'action': args.action, 'targets': ['postgres', 'redis', 'migrate', 'api', 'web'], 'deletes_volumes': False}))
        return
    if args.action == 'setup':
        if (ROOT / '.env').exists():
            print('.env already exists; preserved')
            return
        values = {'RESOLVE_HTTP_PORT': '8088', 'RESOLVE_BOOTSTRAP_ENABLED': 'false', **{name: secrets.token_hex(32) for name in ['POSTGRES_PASSWORD', 'APP_DB_PASSWORD', 'NORTHSTAR_TOKEN', 'CEDAR_TOKEN']}}
        with (ROOT / '.env').open('x', encoding='utf-8') as target:
            target.write('# Local synthetic lab secrets. Never commit or print.\n' + '\n'.join(f'{k}={v}' for k,v in values.items()) + '\n')
        print('Created .env with generated local secrets; values not displayed')
    elif args.action == 'preflight':
        compose('config', '--quiet')
        print('Compose configuration valid; project scope is project-resolve')
    elif args.action == 'start':
        # Respect configured port without displaying secrets.
        values = dict(line.split('=',1) for line in (ROOT / '.env').read_text().splitlines() if line and not line.startswith('#'))
        port = int(values.get('RESOLVE_HTTP_PORT', '8088'))
        with socket.socket() as probe:
            try:
                probe.bind(('127.0.0.1', port))
            except OSError:
                raise SystemExit(f'Port {port} is in use. Inspect the owner before starting; no service was stopped.')
        compose('config', '--quiet')
        compose('up', '-d', '--build', '--wait', 'web')
        print(f'Project Resolve ready at http://127.0.0.1:{port}')
    elif args.action == 'stop':
        compose('stop', 'web', 'api', 'redis', 'postgres')
    elif args.action == 'recover':
        compose('up', '-d', '--wait', 'postgres', 'redis')
        compose('restart', 'api', 'web')
        compose('up', '-d', '--wait', 'web')
        print('Project services recovered; data preserved. Run smoke validation next.')
    else:
        compose('--profile', 'test', 'run', '--build', '--rm', 'test')
        compose('--profile', 'test', 'run', '--build', '--rm', 'frontend-test')


if __name__ == '__main__':
    main()
