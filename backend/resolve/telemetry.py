"""Bounded, process-local request metrics. No client identifiers or payloads."""
import json
import math
import time
from datetime import datetime,timezone
from prometheus_client import CollectorRegistry,Counter,Gauge,Histogram,generate_latest

METHODS=frozenset(('GET','HEAD','POST','PUT','PATCH','DELETE','OPTIONS'))

class Telemetry:
    def __init__(self,routes):
        self.routes=frozenset(routes)
        self.registry=CollectorRegistry()
        labels=('method','route','status_class')
        self.requests=Counter('resolve_http_requests_total','Completed response headers by registered route.',labels,registry=self.registry)
        self.duration=Histogram('resolve_http_request_duration_seconds','Seconds until response headers are available.',labels,buckets=(.005,.01,.025,.05,.1,.25,.5,1,2.5,5,10),registry=self.registry)
        Gauge('resolve_process_start_time_seconds','Process telemetry initialization time.',registry=self.registry).set(time.time())

    def labels(self,method,route,status):
        return {'method':method if method in METHODS else 'OTHER','route':route if route in self.routes else '__unmatched__','status_class':str(status//100)+'xx' if type(status) is int and 100<=status<600 else 'other'}

    def observe(self,method,route,status,duration):
        labels=self.labels(method,route,status)
        duration=duration if math.isfinite(duration) and duration>=0 else 0
        self.requests.labels(**labels).inc()
        self.duration.labels(**labels).observe(duration)

    def log(self,request_id,method,route,status,duration):
        labels=self.labels(method,route,status)
        return json.dumps({'timestamp':datetime.now(timezone.utc).isoformat(),'event':'http_request','service':'resolve-api','request_id':request_id,'method':labels['method'],'route':labels['route'],'status':status,'duration_ms':round(duration*1000,3)},separators=(',',':'))

    def render(self):return generate_latest(self.registry)
