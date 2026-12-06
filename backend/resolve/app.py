from contextlib import asynccontextmanager
import hmac
import logging
import time
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID, uuid4

import psycopg
import redis
from fastapi import Depends, FastAPI, HTTPException, Request, Header
from fastapi.responses import JSONResponse, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .config import Settings
from .store import Store, IdempotencyConflict, KeyLimit
from .identity import Validator, InvalidIdentity, IdentityUnavailable
from .telemetry import Telemetry
from .observability import Observability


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


class APIKeyCreate(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name: str=Field(min_length=1,max_length=64)
    scopes: list[Literal['tickets:read','tickets:write']]=Field(min_length=1,max_length=2)
    ttl_seconds: int=Field(default=2592000,strict=True,ge=300,le=7776000)

    @field_validator('name')
    @classmethod
    def valid_name(cls,value):
        if not value.strip() or any(ord(c)<32 or 127<=ord(c)<=159 for c in value):raise ValueError('Invalid key name')
        return value.strip()

    @field_validator('scopes')
    @classmethod
    def unique_scopes(cls,value):
        if len(set(value))!=len(value):raise ValueError('Duplicate scopes')
        return value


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


class OnboardingAcceptance(BaseModel):
    model_config = ConfigDict(extra='forbid')
    version: int = Field(strict=True,ge=1,le=2147483646)


class TenantAccess(str):
    def __new__(cls, tenant_id, issuer, subject, role):
        value=super().__new__(cls,tenant_id)
        value.issuer=issuer;value.subject=subject;value.role=role
        return value

def create_app(settings=None, *, observability=None):
    settings = settings or Settings.from_env()
    observability=observability or Observability.from_env('resolve-api')
    @asynccontextmanager
    async def lifespan(app):
        try:yield
        finally:observability.shutdown()
    app = FastAPI(lifespan=lifespan,title='Project Resolve API', version='0.1.0', docs_url=None, redoc_url=None)
    store = Store(settings.database_url,observability=observability)
    cache = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=2, socket_timeout=2)
    bearer = HTTPBearer(auto_error=False)
    logger = logging.getLogger('resolve.requests')

    validator=Validator(issuer=settings.public_origin+'/auth/realms/resolve')

    def principal(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
        keys=request.headers.getlist('X-Resolve-API-Key')
        if keys:
            if len(keys)!=1 or 'Authorization' in request.headers:raise HTTPException(400,'Supply exactly one authentication credential')
            if settings.auth_mode!='oidc':raise HTTPException(401,'API key authentication unavailable')
            identity=store.authenticate_key(keys[0])
            if not identity:raise HTTPException(401,'Valid API key required')
            route=request.scope['route'].path
            scope='tickets:read' if request.method=='GET' and route in ('/api/v1/tickets','/api/v1/tickets/{ticket_id}') else 'tickets:write' if request.method=='POST' and route=='/api/v1/tickets' else None
            if scope is None or scope not in identity['scopes']:raise HTTPException(403,'API key scope does not permit this operation')
            return {'integration':identity}
        if settings.auth_mode=='oidc':
            if not credentials:raise HTTPException(401,'Valid identity required',headers={'WWW-Authenticate':'Bearer'})
            try:return validator.validate(credentials.credentials)
            except InvalidIdentity:raise HTTPException(401,'Valid identity required',headers={'WWW-Authenticate':'Bearer'}) from None
            except IdentityUnavailable:raise HTTPException(503,'Identity validation unavailable') from None
        if settings.auth_mode=='bootstrap' and settings.bootstrap_enabled and credentials:
            for token, tenant_id in [(settings.northstar_token,'northstar'),(settings.cedar_token,'cedar')]:
                if hmac.compare_digest(credentials.credentials.encode(),token.encode()):return {'bootstrap_tenant':tenant_id}
        raise HTTPException(401,'Valid local bootstrap credentials required',headers={'WWW-Authenticate':'Bearer'})

    def tenant(request: Request, identity=Depends(principal)):
        if settings.auth_mode=='bootstrap':return identity['bootstrap_tenant']
        if 'integration' in identity:
            key=identity['integration']
            if request.headers.get('X-Resolve-Tenant',key['tenant_id'])!=key['tenant_id']:raise HTTPException(403,'API key belongs to another tenant')
            return TenantAccess(key['tenant_id'],'api-key:'+settings.public_origin,str(key['id']),'integration')
        memberships=store.memberships(identity['iss'],identity['sub'])
        selected=request.headers.get('X-Resolve-Tenant')
        if not selected:
            if len(memberships)>1:raise HTTPException(400,'Select an assigned tenant')
            if len(memberships)==1:selected=memberships[0]['tenant_id']
        member=next((m for m in memberships if m['tenant_id']==selected),None)
        if not member:raise HTTPException(403,'Active tenant membership required')
        role=member['role']
        allowed={'GET':('customer_member','customer_admin','support_engineer'),'POST':('customer_member','customer_admin'),'PATCH':('customer_admin','support_engineer'),'PUT':('customer_admin',),'DELETE':('customer_admin',)}
        if role not in allowed.get(request.method,()):raise HTTPException(403,'Role does not permit this operation')
        access=TenantAccess(selected,identity['iss'],identity['sub'],role)
        if role=='support_engineer':
            raw_reason=request.headers.get('X-Resolve-Support-Reason','')
            reason=raw_reason.strip()
            if not 10<=len(reason)<=240 or any(ord(c)<32 or 127<=ord(c)<=159 for c in raw_reason):raise HTTPException(400,'Supply a support reason of 10-240 characters without controls')
            store.audit_support(access,request.state.request_id,request.method+' '+request.scope['route'].path,reason)
        return access

    def onboarding_admin(access=Depends(tenant)):
        if settings.auth_mode!='oidc' or getattr(access,'role',None)!='customer_admin':
            raise HTTPException(403,'Assigned OIDC customer administrator required')
        return access

    @app.middleware('http')
    async def request_log(request, call_next):
        with observability.span('http.request',root=True):
            request_id = str(uuid4())
            request.state.request_id = request_id
            start = time.perf_counter()
            try:
                response = await call_next(request)
            except Exception:
                # Never export raw exception text, which may include driver credentials.
                response = JSONResponse(status_code=500,content={'detail':'Internal service error'})
            response.headers['X-Request-ID'] = request_id
            response.headers['Cache-Control'] = 'no-store'
            route=getattr(request.scope.get('route'),'path',None)
            if not (route=='/internal/metrics' and request.method=='GET' and response.status_code==200):
                duration=time.perf_counter()-start
                app.state.telemetry.observe(request.method,route,response.status_code,duration)
                logger.warning(app.state.telemetry.log(request_id,request.method,route,response.status_code,duration))
            if not (route=='/internal/metrics' and request.method=='GET' and response.status_code==200):
                observability.request(request.method,route,response.status_code,request_id)
            return response

    @app.get('/internal/metrics')
    def metrics():
        return Response(content=app.state.telemetry.render(),headers={'Content-Type':'text/plain; version=0.0.4; charset=utf-8'})

    @app.exception_handler(psycopg.Error)
    async def database_error(request, exc):
        return JSONResponse(status_code=503, content={'detail': 'Database unavailable; retry after readiness recovers'})

    def service_status():
        db_ok = store.ping()
        try:
            redis_ok = bool(cache.ping())
        except redis.RedisError:
            redis_ok = False
        identity_services = [{'name':'Identity','status':'healthy' if validator.ready() else 'unavailable'}] if settings.auth_mode=='oidc' else []
        return {'checked_at': datetime.now(timezone.utc).isoformat(), 'services': [
            {'name': 'API', 'status': 'healthy'},
            {'name': 'PostgreSQL', 'status': 'healthy' if db_ok else 'unavailable'},
            {'name': 'Redis', 'status': 'healthy' if redis_ok else 'unavailable'},
        ] + identity_services}

    @app.get('/health/live')
    def live():
        return {'status': 'alive'}

    @app.get('/health/ready')
    def ready():
        result = service_status()
        ok = all(s['status'] == 'healthy' for s in result['services'])
        return JSONResponse(status_code=200 if ok else 503, content={'status': 'ready' if ok else 'degraded', **result})

    @app.get('/api/v1/auth-config')
    def auth_config():
        return {'mode':settings.auth_mode}

    @app.get('/api/v1/me')
    def me(identity=Depends(principal)):
        if settings.auth_mode=='oidc':
            return {'auth_mode':'oidc','subject':identity['sub'],'username':identity.get('preferred_username',''),'memberships':store.memberships(identity['iss'],identity['sub'])}
        tenant_id=identity['bootstrap_tenant']
        profile=store.get_organization(tenant_id)
        if not profile:raise HTTPException(404,'Organization not configured')
        return {'tenant_id':tenant_id,'organization':profile['display_name'],'auth_mode':'local-bootstrap'}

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

    @app.get('/api/v1/onboarding')
    def onboarding(access=Depends(onboarding_admin)):
        state=store.onboarding(access)
        if not state:raise HTTPException(404,'Organization not configured')
        return state

    @app.put('/api/v1/onboarding/profile')
    def confirm_onboarding(data:OrganizationUpdate,access=Depends(onboarding_admin)):
        state=store.confirm_onboarding(access,data)
        if not state:raise HTTPException(409,'Configuration changed; refresh and confirm again')
        return state

    @app.post('/api/v1/onboarding/accept')
    def accept_onboarding(data:OnboardingAcceptance,access=Depends(onboarding_admin)):
        measured=service_status()
        checks={service['name']:service['status']=='healthy' for service in measured['services']}
        checks.update(IdentityAuthenticated=True,TenantAssigned=True,ProfileConfirmed=True)
        state=store.accept_onboarding(access,data.version,checks)
        if not state:raise HTTPException(409,'Confirm current organization settings before acceptance')
        return state

    @app.get('/api/v1/onboarding/handoff')
    def onboarding_handoff(access=Depends(onboarding_admin)):
        state=store.onboarding(access)
        if not state or not state['accepted']:raise HTTPException(409,'Current configuration has not passed acceptance')
        profile=state['organization']
        return {'tenant_id':profile['tenant_id'],'organization':profile,'accepted_version':state['accepted_version'],
                'checked_at':state['checked_at'],'checks':state['checks'],'exercise_credit':False}

    @app.get('/api/v1/services')
    def services(tenant_id=Depends(tenant)):
        return service_status()

    @app.get('/api/v1/api-keys')
    def list_keys(access=Depends(onboarding_admin)):
        return store.list_keys(access)

    @app.get('/api/v1/integration')
    def integration_status(access=Depends(onboarding_admin)):
        return store.integration_status(access)

    @app.post('/api/v1/api-keys',status_code=201)
    def create_key(data:APIKeyCreate,access=Depends(onboarding_admin)):
        try:return store.create_key(access,data)
        except KeyLimit:raise HTTPException(409,'At most 20 active keys per tenant') from None

    @app.delete('/api/v1/api-keys/{key_id}',status_code=204)
    def revoke_key(key_id:UUID,access=Depends(onboarding_admin)):
        store.revoke_key(access,key_id)
        return Response(status_code=204)

    @app.get('/api/v1/tickets')
    def list_tickets(tenant_id=Depends(tenant)):
        return store.list_tickets(tenant_id)

    @app.post('/api/v1/tickets', status_code=201)
    def create_ticket(data: TicketCreate, request: Request, idempotency_key: str | None = Header(default=None,alias='Idempotency-Key',min_length=1,max_length=128,pattern=r'^[A-Za-z0-9._:-]+$'), tenant_id=Depends(tenant)):
        if len(request.headers.getlist('Idempotency-Key'))>1:raise HTTPException(400,'Supply one Idempotency-Key')
        if getattr(tenant_id,'role',None)=='integration' and idempotency_key is None:raise HTTPException(400,'Integration writes require Idempotency-Key')
        try:return store.create_ticket(tenant_id,data,idempotency_key=idempotency_key)
        except IdempotencyConflict:raise HTTPException(409,'Idempotency key already used for different content') from None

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

    app.state.telemetry=Telemetry([route.path for route in app.routes])
    observability.routes=app.state.telemetry.routes
    return app
