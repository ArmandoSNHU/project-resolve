import concurrent.futures,json,logging
import pytest
from fastapi.testclient import TestClient
from resolve.app import create_app
from resolve.config import Settings
from resolve.telemetry import Telemetry

def settings():return Settings('postgresql://unused','redis://unused',False,'','')

def test_registry_counts_histogram_and_isolation():
 one=Telemetry(['/fixed']);two=Telemetry(['/fixed'])
 one.observe('GET','/fixed',200,.2)
 values=one.render().decode()
 assert 'resolve_http_requests_total{method="GET",route="/fixed",status_class="2xx"} 1.0' in values
 assert 'resolve_http_request_duration_seconds_count{method="GET",route="/fixed",status_class="2xx"} 1.0' in values
 assert 'le="0.1",method="GET",route="/fixed",status_class="2xx"} 0.0' in values
 assert 'le="0.25",method="GET",route="/fixed",status_class="2xx"} 1.0' in values
 assert 'resolve_http_requests_total{method=' not in two.render().decode()

def test_attacker_values_do_not_expand_labels():
 telemetry=Telemetry(['/fixed'])
 for i in range(500):telemetry.observe('SECRET-'+str(i),'/credential-'+str(i),999,.1)
 values=telemetry.render().decode()
 assert 'SECRET' not in values and 'credential' not in values
 assert 'method="OTHER",route="__unmatched__",status_class="other"' in values
 assert len(values)<6000

def test_concurrent_observations_are_not_lost():
 telemetry=Telemetry(['/fixed'])
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(lambda _:telemetry.observe('GET','/fixed',200,.001),range(200)))
 assert 'resolve_http_requests_total{method="GET",route="/fixed",status_class="2xx"} 200.0' in telemetry.render().decode()

def test_real_requests_log_no_client_secrets_or_raw_paths(caplog):
 app=create_app(settings())
 with TestClient(app) as client,caplog.at_level(logging.WARNING,logger='resolve.requests'):
  first=client.get('/api/v1/tickets?token=CANARY_QUERY',headers={'Authorization':'Bearer CANARY_AUTH','X-Request-ID':'CANARY_ID'})
  second=client.get('/CANARY_PATH',headers={'Cookie':'CANARY_COOKIE'})
  metrics=client.get('/internal/metrics')
 assert first.status_code==401 and second.status_code==404 and metrics.status_code==200
 assert metrics.headers['content-type'].startswith('text/plain; version=0.0.4')
 records=[json.loads(record.message) for record in caplog.records if record.name=='resolve.requests']
 assert len(records)==2
 assert records[0]['request_id']==first.headers['x-request-id'] and records[0]['route']=='/api/v1/tickets'
 assert records[1]['route']=='__unmatched__'
 assert 'CANARY' not in json.dumps(records)+metrics.text

def test_unexpected_exception_is_generic_500_and_measured(caplog,monkeypatch):
 import resolve.app as module
 monkeypatch.setattr(module.Store,'memberships',lambda *args:(_ for _ in ()).throw(RuntimeError('CANARY_EXCEPTION')))
 app=create_app(settings())
 @app.get('/broken')
 def broken():raise RuntimeError('CANARY_EXCEPTION')
 with TestClient(app,raise_server_exceptions=False) as client,caplog.at_level(logging.WARNING,logger='resolve.requests'):
  response=client.get('/broken')
  metrics=client.get('/internal/metrics')
 assert response.status_code==500 and response.json()=={'detail':'Internal service error'}
 assert response.headers['x-request-id']
 assert 'CANARY_EXCEPTION' not in caplog.text+response.text+metrics.text
 assert 'status_class="5xx"' in metrics.text

def test_scrapes_do_not_instrument_themselves():
 with TestClient(create_app(settings())) as client:
  one=client.get('/internal/metrics');two=client.get('/internal/metrics')
 assert one.content==two.content

def test_actual_readiness_failure_is_measured_without_database_details(monkeypatch):
 import resolve.app as module
 from types import SimpleNamespace
 monkeypatch.setattr(module.Store,'ping',lambda _:False)
 monkeypatch.setattr(module.redis.Redis,'from_url',lambda *args,**kwargs:SimpleNamespace(ping=lambda:True))
 with TestClient(create_app(settings())) as client:
  response=client.get('/health/ready')
  metrics=client.get('/internal/metrics')
 assert response.status_code==503
 assert 'route="/health/ready",status_class="5xx"} 1.0' in metrics.text

def test_failed_metrics_render_is_not_silently_excluded(monkeypatch,caplog):
 app=create_app(settings())
 original=app.state.telemetry.render
 monkeypatch.setattr(app.state.telemetry,'render',lambda:(_ for _ in ()).throw(RuntimeError('CANARY_RENDER')))
 with TestClient(app,raise_server_exceptions=False) as client,caplog.at_level(logging.WARNING,logger='resolve.requests'):
  response=client.get('/internal/metrics')
 assert response.status_code==500
 assert 'route="/internal/metrics",status_class="5xx"} 1.0' in original().decode()
 assert 'CANARY_RENDER' not in caplog.text+response.text
 assert json.loads(next(record.message for record in caplog.records if record.name=='resolve.requests'))['status']==500
