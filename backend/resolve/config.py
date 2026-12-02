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
    public_origin: str = 'https://localhost:8443'

    def __post_init__(self):
        if self.public_origin not in ('https://localhost:8443', 'https://localhost:9443'):
            raise ValueError('Unapproved public origin')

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
        return cls(os.environ['DATABASE_URL'], os.environ['REDIS_URL'], enabled, northstar, cedar, mode, os.getenv('RESOLVE_PUBLIC_ORIGIN', 'https://localhost:8443'))
