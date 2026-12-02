"""Read one mounted service configuration without exposing credentials in errors."""
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

CONFIG_PATH=Path('/run/secrets/resolve-webhooks.json')

def load_config(path=CONFIG_PATH,role='worker'):
    try:
        path=Path(path)
        if role not in ('worker','receiver') or path.resolve()!=path.absolute() or not path.is_file() or path.stat().st_size>65536:raise ValueError()
        value=json.loads(path.read_bytes())
        if set(value)!={'database_url','keys'}:raise ValueError()
        url=urlsplit(value['database_url'])
        if url.scheme!='postgresql' or url.hostname!='postgres' or url.port!=5432 or url.path!='/resolve' or url.query or url.fragment:raise ValueError()
        if url.username!='resolve_'+role or not re.fullmatch(r'[0-9a-f]{64}',url.password or ''):raise ValueError()
        keys=value['keys']
        if not isinstance(keys,dict) or not 1<=len(keys)<=100:raise ValueError()
        for tenant,secret in keys.items():
            if not re.fullmatch(r'[a-z][a-z0-9-]{1,47}',tenant) or not isinstance(secret,str) or not re.fullmatch(r'[0-9a-f]{64}',secret):raise ValueError()
        if len(set(keys.values()))!=len(keys) or url.password in keys.values():raise ValueError()
        return value['database_url'],{tenant:bytes.fromhex(secret) for tenant,secret in keys.items()}
    except (OSError,ValueError,TypeError,KeyError,AttributeError):raise ValueError('Invalid webhook runtime configuration') from None
