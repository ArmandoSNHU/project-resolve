"""Private signed webhook inbox. No public listener is configured by this module."""
import hashlib
import psycopg
from fastapi import FastAPI,Request
from fastapi.responses import JSONResponse
from .delivery_store import ReceiptConflict
from .webhook_protocol import MAX_BODY,InvalidWebhook,parse_event,verify

def create_receiver(*,store,keys):
    app=FastAPI(title='Resolve private receiver',docs_url=None,redoc_url=None,openapi_url=None)

    @app.get('/health/live')
    def live():return {'status':'alive'}

    @app.get('/health/ready')
    def ready():
        try:
            with store.connection() as conn:conn.execute('SELECT event_id FROM webhook_receipts LIMIT 0')
            return {'status':'ready'}
        except psycopg.Error:return JSONResponse({'status':'unavailable'},status_code=503)

    @app.post('/events')
    async def receive(request:Request):
        if request.headers.get('content-type','').split(';')[0].strip()!='application/json':return JSONResponse({'status':'unsupported_type'},status_code=415)
        chunks=[];size=0
        async for chunk in request.stream():
            size+=len(chunk)
            if size>MAX_BODY:return JSONResponse({'status':'too_large'},status_code=413)
            chunks.append(chunk)
        body=b''.join(chunks)
        try:
            parsed=parse_event(body);secret=keys.get(parsed['tenant_id'])
            if secret is None:raise InvalidWebhook()
            event=verify(body,[(name.decode('latin-1'),value.decode('latin-1')) for name,value in request.headers.raw],secret)
        except InvalidWebhook:return JSONResponse({'status':'unauthorized'},status_code=401)
        try:
            result=store.accept(event,hashlib.sha256(body).hexdigest())
            return JSONResponse({'status':result},status_code=201 if result=='accepted' else 200)
        except ReceiptConflict:return JSONResponse({'status':'conflict'},status_code=409)
        except psycopg.Error:return JSONResponse({'status':'unavailable'},status_code=503)

    return app
