import hmac
import logging
import time
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID, uuid4

import psycopg
import redis
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .config import Settings
from .store import Store


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(default='', max_length=4000)
    severity: Literal['S1', 'S2', 'S3'] | None = None

    @field_validator('title')
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError('Title cannot be blank')
        return value.strip()


class TicketUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    status: Literal['open', 'investigating', 'resolved']


class OrganizationUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    display_name: str = Field(min_length=1, max_length=120)
    timezone: Literal['UTC', 'America/Chicago', 'Europe/London']
    default_severity: Literal['S1', 'S2', 'S3']
    version: int = Field(strict=True, ge=1, le=2147483646)

    @field_validator('display_name')
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError('Organization name cannot be blank')
        return value.strip()


def create_app(settings=None):
    settings = settings or Settings.from_env()
    app = FastAPI(title='Project Resolve API', version='0.1.0', docs_url=None, redoc_url=None)
    store = Store(settings.database_url)
    cache = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=2, socket_timeout=2)
    bearer = HTTPBearer(auto_error=False)
    logger = logging.getLogger('resolve.requests')

    def tenant(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
        if settings.bootstrap_enabled and credentials:
            for token, tenant_id in [(settings.northstar_token, 'northstar'), (settings.cedar_token, 'cedar')]:
                if hmac.compare_digest(credentials.credentials.encode(), token.encode()):
                    return tenant_id
        raise HTTPException(401, 'Valid local bootstrap credentials required', headers={'WWW-Authenticate': 'Bearer'})

    @app.middleware('http')
    async def request_log(request, call_next):
        request_id = str(uuid4())
        start = time.perf_counter()
        response = await call_next(request)
        response.headers['X-Request-ID'] = request_id
        response.headers['Cache-Control'] = 'no-store'
        # No headers, query strings, credentials, or request bodies in logs.
        logger.warning('request_id=%s method=%s status=%s duration_ms=%.2f', request_id, request.method, response.status_code, (time.perf_counter() - start) * 1000)
        return response

    @app.exception_handler(psycopg.Error)
    async def database_error(request, exc):
        return JSONResponse(status_code=503, content={'detail': 'Database unavailable; retry after readiness recovers'})

    def service_status():
        db_ok = store.ping()
        try:
            redis_ok = bool(cache.ping())
        except redis.RedisError:
            redis_ok = False
        return {'checked_at': datetime.now(timezone.utc).isoformat(), 'services': [
            {'name': 'API', 'status': 'healthy'},
            {'name': 'PostgreSQL', 'status': 'healthy' if db_ok else 'unavailable'},
            {'name': 'Redis', 'status': 'healthy' if redis_ok else 'unavailable'},
        ]}

    @app.get('/health/live')
    def live():
        return {'status': 'alive'}

    @app.get('/health/ready')
    def ready():
        result = service_status()
        ok = all(s['status'] == 'healthy' for s in result['services'])
        return JSONResponse(status_code=200 if ok else 503, content={'status': 'ready' if ok else 'degraded', **result})

    @app.get('/api/v1/me')
    def me(tenant_id=Depends(tenant)):
        profile = store.get_organization(tenant_id)
        if not profile:
            raise HTTPException(404, 'Organization not configured')
        return {'tenant_id': tenant_id, 'organization': profile['display_name'], 'auth_mode': 'local-bootstrap'}

    @app.get('/api/v1/organization')
    def get_organization(tenant_id=Depends(tenant)):
        profile = store.get_organization(tenant_id)
        if not profile:
            raise HTTPException(404, 'Organization not configured')
        return profile

    @app.put('/api/v1/organization')
    def update_organization(data: OrganizationUpdate, tenant_id=Depends(tenant)):
        profile = store.update_organization(tenant_id, data)
        if not profile:
            raise HTTPException(409, 'Configuration changed; refresh and review before saving')
        return profile

    @app.get('/api/v1/services')
    def services(tenant_id=Depends(tenant)):
        return service_status()

    @app.get('/api/v1/tickets')
    def list_tickets(tenant_id=Depends(tenant)):
        return store.list_tickets(tenant_id)

    @app.post('/api/v1/tickets', status_code=201)
    def create_ticket(data: TicketCreate, tenant_id=Depends(tenant)):
        return store.create_ticket(tenant_id, data)

    @app.get('/api/v1/tickets/{ticket_id}')
    def get_ticket(ticket_id: UUID, tenant_id=Depends(tenant)):
        result = store.get_ticket(tenant_id, ticket_id)
        if not result:
            raise HTTPException(404, 'Ticket not found')
        return result

    @app.patch('/api/v1/tickets/{ticket_id}')
    def update_ticket(ticket_id: UUID, data: TicketUpdate, tenant_id=Depends(tenant)):
        result = store.update_ticket(tenant_id, ticket_id, data.status)
        if not result:
            raise HTTPException(404, 'Ticket not found')
        return result

    return app
