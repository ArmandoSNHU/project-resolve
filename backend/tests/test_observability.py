import concurrent.futures,json,os
import pytest
from fastapi.testclient import TestClient
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.logs.export import InMemoryLogRecordExporter
from resolve.observability import Observability, FixedSession
from resolve.app import create_app
from resolve.config import Settings

def fixture():
    spans=InMemorySpanExporter();logs=InMemoryLogRecordExporter()
    return Observability('resolve-api',span_exporter=spans,log_exporter=logs),spans,logs

def test_nested_spans_and_safe_logs_ignore_exception_data():
    obs,spans,logs=fixture()
    with obs.span('http.request',root=True) as parent:
        with pytest.raises(RuntimeError),obs.span('db.transaction'):
            raise RuntimeError('CANARY_PASSWORD')
        obs.request('GET','/health/live',200,'00000000-0000-4000-8000-000000000001')
    exported=spans.get_finished_spans();child,root=exported
    assert child.parent.span_id==root.context.span_id
    assert child.kind.name=='CLIENT' and root.kind.name=='SERVER'
    assert child.context.trace_id==root.context.trace_id
    assert child.status.status_code.name=='ERROR' and not child.events
    assert 'CANARY' not in ''.join(x.to_json() for x in exported)
    record=logs.get_finished_logs()[0].log_record
    assert record.trace_id==root.context.trace_id and record.span_id==root.context.span_id
    assert record.body=='http_request'
    obs.shutdown()

def test_client_canaries_and_trace_context_are_not_exported():
    obs,spans,logs=fixture();app=create_app(Settings('postgresql://unused','redis://unused',False,'',''),observability=obs)
    with TestClient(app) as client:
        response=client.get('/CANARY_PATH?password=CANARY_QUERY',headers={'Authorization':'Bearer CANARY_AUTH','traceparent':'00-'+'1'*32+'-'+'2'*16+'-01','baggage':'password=CANARY_BAGGAGE'})
    root=spans.get_finished_spans()[0]
    assert root.parent is None and root.context.trace_id!=int('1'*32,16)
    assert root.attributes['http.route']=='__unmatched__'
    assert root.attributes['resolve.request_id']==response.headers['x-request-id']
    assert 'CANARY' not in root.to_json()+str(logs.get_finished_logs()[0].log_record.attributes)

def test_concurrent_root_contexts_are_independent():
    obs,spans,logs=fixture()
    def work(_):
        with obs.span('http.request',root=True):
            with obs.span('db.transaction'):pass
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(work,range(30)))
    exported=spans.get_finished_spans();roots=[s for s in exported if s.parent is None]
    assert len(roots)==30 and len({s.context.trace_id for s in roots})==30
    assert len(exported)==60
    obs.shutdown()

def test_fixed_session_rejects_destinations_and_redirects(monkeypatch):
    import requests
    session=FixedSession('/v1/traces')
    assert session.trust_env is False
    with pytest.raises(ValueError):session.post('http://evil.invalid/v1/traces',data=b'x')
    captured={}
    def request(self,method,url,**kwargs):
        captured.update(kwargs);response=requests.Response();response.status_code=302;response._content_consumed=True;return response
    monkeypatch.setattr(requests.Session,'request',request)
    with pytest.raises(ValueError):session.post('http://otel-collector:4318/v1/traces',data=b'x')
    assert captured['allow_redirects'] is False

def test_disabled_mode_has_no_exporters_or_recording(monkeypatch):
    monkeypatch.delenv('RESOLVE_TELEMETRY_ENABLED',raising=False)
    obs=Observability.from_env('resolve-api')
    with obs.span('http.request',root=True) as span:assert not span.is_recording()
    obs.shutdown()

def test_database_transaction_child_of_request():
    if not os.getenv('DATABASE_URL'):pytest.skip('Requires isolated Compose test database')
    obs,spans,logs=fixture();app=create_app(Settings.from_env(),observability=obs)
    with TestClient(app) as client:
        response=client.get('/api/v1/tickets',headers={'Authorization':'Bearer '+os.environ['NORTHSTAR_TOKEN']})
    assert response.status_code==200
    exported=spans.get_finished_spans();root=next(s for s in exported if s.name=='http.request');child=next(s for s in exported if s.name=='db.transaction')
    assert child.parent.span_id==root.context.span_id and child.context.trace_id==root.context.trace_id
    assert set(child.attributes)=={'db.system.name'}


def test_enabled_exporters_ignore_environment_and_fail_without_breaking_request(monkeypatch):
    from unittest.mock import patch
    import requests
    monkeypatch.setenv('OTEL_EXPORTER_OTLP_HEADERS','authorization=CANARY_AUTH')
    monkeypatch.setenv('OTEL_RESOURCE_ATTRIBUTES','secret=CANARY_RESOURCE')
    captured=[]
    def transport(self,method,url,**kwargs):
        captured.append((url,kwargs,self.trust_env,dict(self.headers)))
        raise requests.ConnectionError('collector unavailable')
    with patch.object(requests.Session,'request',transport):
        obs=Observability('resolve-api',enabled=True)
        with obs.span('http.request',root=True):
            obs.request('GET','/health/live',200,'00000000-0000-4000-8000-000000000001')
        obs.shutdown()
    assert captured
    assert all(url in ('http://otel-collector:4318/v1/traces','http://otel-collector:4318/v1/logs') for url,*_ in captured)
    assert all(not trust and not headers and args['headers']=={'Content-Type':'application/x-protobuf'} and args['allow_redirects'] is False for _,args,trust,headers in captured)
    assert b'CANARY' not in b''.join(args['data'] for _,args,_,_ in captured)


@pytest.mark.parametrize('failure',['exception','response'])
def test_exporter_diagnostics_never_echo_transport_data(monkeypatch,caplog,failure):
    import requests
    def transport(self,method,url,**kwargs):
        if failure=='exception':raise ValueError('CANARY_TRANSPORT_ERROR')
        response=requests.Response();response.status_code=400;response.reason='CANARY_REASON';response._content=b'CANARY_BODY';response._content_consumed=True;return response
    monkeypatch.setattr(requests.Session,'request',transport)
    obs=Observability('resolve-api',enabled=True)
    with obs.span('http.request',root=True):obs.request('GET','/health/live',200,'00000000-0000-4000-8000-000000000001')
    obs.shutdown()
    assert 'CANARY' not in caplog.text
