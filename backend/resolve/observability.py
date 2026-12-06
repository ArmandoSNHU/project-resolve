"""Explicit safe OTel signals. No automatic HTTP/SQL/exception instrumentation."""
import os,re
from contextlib import contextmanager
import requests
from opentelemetry import trace
from opentelemetry.context import Context
from opentelemetry.logs import SeverityNumber
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider,SpanLimits
from opentelemetry.sdk.trace.sampling import ALWAYS_ON
from opentelemetry.sdk.trace.export import BatchSpanProcessor,SimpleSpanProcessor
from opentelemetry.sdk.logs import LoggerProvider
from opentelemetry.sdk.logs.export import BatchLogRecordProcessor,SimpleLogRecordProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.http.log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.http import Compression

class FixedSession(requests.Session):
    def __init__(self,path):
        super().__init__()
        if path not in ('/v1/traces','/v1/logs'):raise ValueError('Unsupported signal')
        self.endpoint='http://otel-collector:4318'+path
        self.trust_env=False

    def request(self,method,url,**kwargs):
        if method.upper()!='POST' or url!=self.endpoint:raise ValueError('Unsupported export destination')
        # Ignore exporter environment headers, auth, proxies and cookies.
        self.headers.clear();self.cookies.clear();self.auth=None
        kwargs.update(headers={'Content-Type':'application/x-protobuf'},allow_redirects=False,proxies={},auth=(),cookies={},timeout=2)
        try:response=super().request(method,url,**kwargs)
        except requests.Timeout:raise requests.Timeout('Telemetry export timed out') from None
        except requests.ConnectionError:raise requests.ConnectionError('Telemetry collector unavailable') from None
        except Exception:raise ValueError('Telemetry export failed') from None
        # SDK retry diagnostics include reason/error text; never forward remote text.
        response.reason='Telemetry HTTP response'
        if 300<=response.status_code<400:
            response.close();raise ValueError('Export redirect refused')
        return response

class Observability:
    def __init__(self,service,*,enabled=False,span_exporter=None,log_exporter=None):
        if service not in ('resolve-api','resolve-worker','resolve-receiver'):raise ValueError('Unsupported service')
        self.routes=frozenset(('/health/live','/health/ready'))
        self.provider=None;self.logs=None;self.logger=None
        self.tracer=trace.NoOpTracer()
        if not enabled and span_exporter is None and log_exporter is None:return
        resource=Resource({'service.name':service,'service.namespace':'project-resolve'})
        self.provider=TracerProvider(resource=resource,sampler=ALWAYS_ON,span_limits=SpanLimits(max_attributes=8,max_events=0,max_links=0,max_attribute_length=160),shutdown_on_exit=False)
        self.logs=LoggerProvider(resource=resource,shutdown_on_exit=False)
        if enabled:
            args={'headers':{},'timeout':2,'compression':Compression.NoCompression,'max_request_size':65536}
            span_exporter=OTLPSpanExporter(endpoint='http://otel-collector:4318/v1/traces',session=FixedSession('/v1/traces'),**args)
            log_exporter=OTLPLogExporter(endpoint='http://otel-collector:4318/v1/logs',session=FixedSession('/v1/logs'),**args)
            batch={'max_queue_size':512,'max_export_batch_size':64,'schedule_delay_millis':1000,'export_timeout_millis':2000}
            self.provider.add_span_processor(BatchSpanProcessor(span_exporter,**batch))
            self.logs.add_log_record_processor(BatchLogRecordProcessor(log_exporter,**batch))
        else:
            if span_exporter:self.provider.add_span_processor(SimpleSpanProcessor(span_exporter))
            if log_exporter:self.logs.add_log_record_processor(SimpleLogRecordProcessor(log_exporter))
        self.tracer=self.provider.get_tracer('resolve.explicit','1')
        self.logger=self.logs.get_logger('resolve.explicit','1')

    @classmethod
    def from_env(cls,service):
        value=os.getenv('RESOLVE_TELEMETRY_ENABLED','false')
        if value not in ('true','false'):raise ValueError('Invalid telemetry switch')
        return cls(service,enabled=value=='true')

    @contextmanager
    def span(self,name,*,root=False):
        if name not in ('http.request','db.transaction','webhook.delivery','webhook.receive'):raise ValueError('Unsupported span')
        kind=trace.SpanKind.SERVER if name in ('http.request','webhook.receive') else trace.SpanKind.CLIENT if name=='db.transaction' else trace.SpanKind.PRODUCER
        with self.tracer.start_as_current_span(name,kind=kind,context=Context() if root else None,record_exception=False,set_status_on_exception=False) as span:
            if name=='db.transaction':span.set_attribute('db.system.name','postgresql')
            try:yield span
            except Exception:
                span.set_status(trace.StatusCode.ERROR)
                raise

    def request(self,method,route,status,request_id):
        method=method if method in ('GET','HEAD','POST','PUT','PATCH','DELETE','OPTIONS') else 'OTHER'
        route=route if route in self.routes else '__unmatched__'
        if type(status) is not int or not 100<=status<=599:raise ValueError('Invalid response status')
        if not re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',request_id):raise ValueError('Invalid generated request ID')
        attributes={'http.request.method':method,'http.route':route,'http.response.status_code':status,'resolve.request_id':request_id}
        span=trace.get_current_span()
        for key,value in attributes.items():span.set_attribute(key,value)
        if status>=500:span.set_status(trace.StatusCode.ERROR)
        if self.logger:self.logger.emit(body='http_request',severity_number=SeverityNumber.ERROR if status>=500 else SeverityNumber.INFO,attributes=attributes)

    def shutdown(self):
        if self.provider:self.provider.shutdown()
        if self.logs:self.logs.shutdown()
