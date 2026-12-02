"""Consume one short-lived browser credential handoff; never an authentication validator."""
import base64
import json
from pathlib import Path
import time

ROOT=Path(__file__).resolve().parents[1]
ISSUER='https://localhost:8443/auth/realms/resolve'


def consume():
    path=ROOT/'secrets/identity/tool-tokens.json'
    if path.resolve()!=path.absolute():raise ValueError('Linked credential path refused')
    try:
        if path.stat().st_size>32768:raise ValueError('Credential handoff too large')
        values=json.loads(path.read_text(encoding='utf-8'))
        if set(values)!={'token','cedar_token'}:raise ValueError('Invalid credential handoff')
        for token in values.values():
            if not isinstance(token,str) or len(token)>16000:raise ValueError('Invalid token')
            parts=token.split('.')
            if len(parts)!=3:raise ValueError('Invalid token')
            claims=json.loads(base64.urlsafe_b64decode(parts[1]+'='*((4-len(parts[1])%4)%4)))
            aud=claims.get('aud',[])
            if isinstance(aud,str):aud=[aud]
            if (claims.get('iss')!=ISSUER or claims.get('azp')!='resolve-web' or 'resolve-api' not in aud
                    or type(claims.get('exp')) not in (int,float) or not 30<claims['exp']-time.time()<=150):
                raise ValueError('Token origin or remaining lifetime invalid')
        return {'base_url':'https://localhost:8443','auth_mode':'oidc',**values}
    except Exception:
        raise ValueError('Invalid transient browser credentials') from None
    finally:
        path.unlink(missing_ok=True)


def discard():
    path=ROOT/'secrets/identity/tool-tokens.json'
    if path.resolve()!=path.absolute():raise ValueError('Linked credential path refused')
    path.unlink(missing_ok=True)
