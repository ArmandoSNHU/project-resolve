import os
from dataclasses import dataclass


@dataclass(frozen=True, repr=False)
class Settings:
    database_url: str
    redis_url: str
    bootstrap_enabled: bool
    northstar_token: str
    cedar_token: str
    auth_mode: str = 'bootstrap'

    @classmethod
    def from_env(cls):
        enabled = os.getenv('RESOLVE_BOOTSTRAP_ENABLED', 'false') == 'true'
        mode = os.getenv('RESOLVE_AUTH_MODE', 'bootstrap' if enabled else 'disabled')
        if mode not in ('bootstrap','oidc','disabled') or (mode=='oidc' and enabled):
            raise ValueError('Authentication modes must be exclusive')
        northstar = os.getenv('NORTHSTAR_TOKEN', '')
        cedar = os.getenv('CEDAR_TOKEN', '')
        if enabled and (min(len(northstar), len(cedar)) < 32 or northstar == cedar):
            raise ValueError('Bootstrap requires two distinct secrets of at least 32 characters')
        return cls(os.environ['DATABASE_URL'], os.environ['REDIS_URL'], enabled, northstar, cedar, mode)
