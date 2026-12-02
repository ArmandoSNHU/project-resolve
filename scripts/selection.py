"""Nonsecret authentication selection; block legacy lifecycle downgrades."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def state_path():
    path=ROOT/'secrets/identity/auth-mode.json'
    if path.resolve()!=path.absolute():raise ValueError('Linked mode state refused')
    return path

def read_mode():
    path=state_path()
    if not path.exists():return None
    mode=json.loads(path.read_text())['mode']
    if mode not in ('oidc','bootstrap'):raise ValueError('Invalid mode state')
    return mode

def save_mode(mode):
    if mode not in ('oidc','bootstrap'):raise ValueError('Invalid mode')
    path=state_path();temporary=path.with_suffix('.pending')
    if temporary.exists():raise ValueError('Pending mode state needs inspection')
    with temporary.open('x',encoding='ascii') as output:json.dump({'mode':mode},output)
    temporary.replace(path)

def guard_legacy(args):
    if read_mode()=='oidc' and any(arg in ('up','start','restart') for arg in args):
        raise ValueError('OIDC selected: use auth_mode.py for service recreation; explicit bootstrap recovery required to downgrade')
