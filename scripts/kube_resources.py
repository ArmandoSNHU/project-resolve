"""Pure, reviewable K1 workload manifests; no cluster mutation or secret values."""
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
NAMESPACE='project-resolve'
OWNER='resolve-k1'
IMAGES={
 'postgres':'postgres:18.7-alpine3.24@sha256:0115267ab5a509022df9319c77be365cef335adb71556c75f60f5360ee247e71',
 'redis':'redis:8.8.4@sha256:20ffc84326887d4d951e0d173c790f105a2daa836d1610ca126cbae27d617894',
 'keycloak':'quay.io/keycloak/keycloak:26.8.2@sha256:7e66a96e4739239070aeaf72e4c5decf0f7f682cfc725b9f7ea2b336eaba38b3'}
ALLOWED={'Secret':{'database','realm-seed','web-tls','webhook-worker-v1','webhook-receiver-v1'},'ConfigMap':{'web-config','initialize-code'},'PersistentVolumeClaim':{'postgres-data'},
 'Service':{'postgres','redis','keycloak','api','web','webhook-receiver'},'StatefulSet':{'postgres'},
 'Deployment':{'redis','keycloak','api','web','webhook-worker','webhook-receiver'},'Job':{'initialize-v1','migrate-v10'},
 'ServiceAccount':{'diagnostic-reader'},'Role':{'diagnostic-reader'},'RoleBinding':{'diagnostic-reader'},'ResourceQuota':{'lab-budget'}}

def namespace_quota():
    return resource('ResourceQuota','lab-budget',{'hard':{'requests.cpu':'3','limits.cpu':'12','requests.memory':'6Gi','limits.memory':'6Gi','pods':'20','persistentvolumeclaims':'2','requests.storage':'10Gi'}})

def diagnostic_rbac():
    name='diagnostic-reader';base={'apiVersion':'rbac.authorization.k8s.io/v1','metadata':metadata(name)}
    rules=[{'apiGroups':[group],'resources':names,'verbs':['get','list','watch']} for group,names in [('', ['pods','services','events']),('apps',['deployments','replicasets','statefulsets']),('batch',['jobs']),('discovery.k8s.io',['endpointslices'])]]
    return [{'apiVersion':'v1','kind':'ServiceAccount','metadata':metadata(name),'automountServiceAccountToken':False},
      {**base,'kind':'Role','rules':rules},
      {**base,'kind':'RoleBinding','roleRef':{'apiGroup':'rbac.authorization.k8s.io','kind':'Role','name':name},'subjects':[{'kind':'ServiceAccount','name':name,'namespace':NAMESPACE}]}]

def validate_diagnostic_rbac(item):
    expected=next(value for value in diagnostic_rbac() if value['kind']==item['kind'])
    # Server metadata is allowed, authorization content must match exactly.
    actual={k:v for k,v in item.items() if k!='metadata'}
    if item['kind']=='ServiceAccount':
        for key in ('secrets','imagePullSecrets'):
            if actual.get(key):raise ValueError('Unexpected service account credentials')
            actual.pop(key,None)
    if actual!={k:v for k,v in expected.items() if k!='metadata'}:raise ValueError('Diagnostic RBAC drift refused')

def metadata(name):
    return {'name':name,'namespace':NAMESPACE,'labels':{'app.kubernetes.io/part-of':NAMESPACE,'app.kubernetes.io/managed-by':OWNER}}

def resource(kind,name,spec):
    return {'apiVersion':{'Deployment':'apps/v1','StatefulSet':'apps/v1','Job':'batch/v1'}.get(kind,'v1'),'kind':kind,'metadata':metadata(name),'spec':spec}

def env(name,value):return {'name':name,'value':value}
def secret(name,key,source='database'):
    return {'name':name,'valueFrom':{'secretKeyRef':{'name':source,'key':key}}}

def probe(port,path):return {'httpGet':{'path':path,'port':port},'periodSeconds':5,'timeoutSeconds':3,'failureThreshold':6}

def workload(kind,name,image,uid,memory,cpu,**extra):
    container={'name':name,'image':image,'imagePullPolicy':'Never',
      'securityContext':{'allowPrivilegeEscalation':False,'capabilities':{'drop':['ALL']}},
      'resources':{'requests':{'cpu':'100m','memory':memory},'limits':{'cpu':cpu,'memory':memory}},**extra}
    pod={'automountServiceAccountToken':False,'securityContext':{'runAsNonRoot':True,'runAsUser':uid,'runAsGroup':uid,'fsGroup':uid,'seccompProfile':{'type':'RuntimeDefault'}},'containers':[container]}
    template={'metadata':{'labels':{'app':name,'app.kubernetes.io/part-of':NAMESPACE}},'spec':pod}
    spec={'template':template}
    if kind=='Job':spec.update({'backoffLimit':0,'activeDeadlineSeconds':300});pod['restartPolicy']='Never'
    else:spec.update({'replicas':1,'selector':{'matchLabels':{'app':name}}})
    if kind=='StatefulSet':spec['serviceName']=name
    if kind=='Deployment':spec['strategy']={'type':'Recreate'}
    return resource(kind,name,spec)

def volume(item,name,source,path):
    pod=item['spec']['template']['spec'];pod.setdefault('volumes',[]).append({'name':name,**source})
    pod['containers'][0].setdefault('volumeMounts',[]).append({'name':name,'mountPath':path,'readOnly':'secret' in source or 'configMap' in source})

def nginx():
    text=(ROOT/'infra/nginx-oidc.conf').read_text()
    start=text.index('        # Only the fixed local SAML broker')
    end=text.index('        location /idp/',start)
    return (text[:start]+text[end:]).replace('localhost:8443','localhost:9443').replace('X-Forwarded-Port 8443','X-Forwarded-Port 9443')

def manifests(api_image,web_image):
    if not re.fullmatch(r'resolve-api:k1-[a-z0-9-]+',api_image) or not re.fullmatch(r'resolve-web:k1-[a-z0-9-]+',web_image):raise ValueError('Unapproved local image tag')
    items=[resource('PersistentVolumeClaim','postgres-data',{'accessModes':['ReadWriteOnce'],'storageClassName':'standard','resources':{'requests':{'storage':'5Gi'}}})]
    items.append({'apiVersion':'v1','kind':'ConfigMap','metadata':metadata('web-config'),'data':{'nginx.conf':nginx()}})
    for name,port in [('postgres',5432),('redis',6379),('keycloak',8080),('api',8000),('web',8443)]:
        items.append(resource('Service',name,{'type':'ClusterIP','selector':{'app':name},'ports':[{'name':'service','port':port,'targetPort':port}]}))
    pg=workload('StatefulSet','postgres',IMAGES['postgres'],70,'768Mi','1',
        env=[env('POSTGRES_DB','resolve'),env('POSTGRES_USER','resolve_admin'),secret('POSTGRES_PASSWORD','admin')],
        readinessProbe={'exec':{'command':['pg_isready','-U','resolve_admin','-d','resolve']},'periodSeconds':5},
        livenessProbe={'exec':{'command':['pg_isready','-U','resolve_admin','-d','resolve']},'periodSeconds':10,'initialDelaySeconds':30})
    volume(pg,'data',{'persistentVolumeClaim':{'claimName':'postgres-data'}},'/var/lib/postgresql');items.append(pg)
    redis=workload('Deployment','redis',IMAGES['redis'],999,'128Mi','500m',
        args=['redis-server','--maxmemory','64mb','--maxmemory-policy','allkeys-lru','--save','','--appendonly','no'],
        readinessProbe={'exec':{'command':['redis-cli','ping']},'periodSeconds':5},
        livenessProbe={'exec':{'command':['redis-cli','ping']},'periodSeconds':10})
    volume(redis,'data',{'emptyDir':{}},'/data');items.append(redis)
    keycloak=workload('Deployment','keycloak',IMAGES['keycloak'],1000,'1536Mi','2',args=['start','--import-realm'],
        env=[env('KC_DB','postgres'),env('KC_DB_URL','jdbc:postgresql://postgres:5432/keycloak'),env('KC_DB_USERNAME','resolve_identity'),secret('KC_DB_PASSWORD','identity'),
             env('KC_HOSTNAME','https://localhost:9443/auth'),env('KC_HTTP_RELATIVE_PATH','/auth'),env('KC_HTTP_ENABLED','true'),
             env('KC_PROXY_HEADERS','xforwarded'),env('KC_HEALTH_ENABLED','true'),env('KC_HTTP_MANAGEMENT_RELATIVE_PATH','/'),env('KC_HTTP_ACCESS_LOG_ENABLED','false')],
        readinessProbe=probe(9000,'/health/ready'),livenessProbe=probe(9000,'/health/live'),startupProbe={**probe(9000,'/health/started'),'failureThreshold':60})
    volume(keycloak,'realm',{'secret':{'secretName':'realm-seed','defaultMode':288}},'/opt/keycloak/data/import');items.append(keycloak)
    api=workload('Deployment','api',api_image,10001,'384Mi','1',
        env=[secret('DATABASE_URL','app-url'),env('REDIS_URL','redis://redis:6379/0'),env('RESOLVE_AUTH_MODE','oidc'),env('RESOLVE_BOOTSTRAP_ENABLED','false'),env('RESOLVE_PUBLIC_ORIGIN','https://localhost:9443')],
        readinessProbe=probe(8000,'/health/ready'),livenessProbe=probe(8000,'/health/live'));items.append(api)
    web=workload('Deployment','web',web_image,101,'128Mi','500m',
        readinessProbe={'httpGet':{'path':'/health/live','port':8443,'scheme':'HTTPS'},'periodSeconds':5},
        livenessProbe={'tcpSocket':{'port':8443},'periodSeconds':10})
    web['spec']['template']['spec']['containers'][0]['securityContext']['readOnlyRootFilesystem']=True
    volume(web,'config',{'configMap':{'name':'web-config'}},'/etc/nginx')
    # Mount a single config file so image mime.types remains present.
    web['spec']['template']['spec']['containers'][0]['volumeMounts'][-1].update({'mountPath':'/etc/nginx/nginx.conf','subPath':'nginx.conf'})
    volume(web,'tls',{'secret':{'secretName':'web-tls','defaultMode':288}},'/etc/resolve-tls')
    volume(web,'tmp',{'emptyDir':{'medium':'Memory','sizeLimit':'64Mi'}},'/tmp');items.append(web)
    for item in items:validate(item)
    return items

def validate(item):
    kind=item.get('kind');meta=item.get('metadata',{})
    if kind not in ALLOWED or meta.get('name') not in ALLOWED[kind] or meta.get('namespace')!=NAMESPACE:raise ValueError('Unapproved resource scope')
    if meta.get('labels',{}).get('app.kubernetes.io/managed-by')!=OWNER:raise ValueError('Unowned desired resource')
    if kind in ('ServiceAccount','Role','RoleBinding'):validate_diagnostic_rbac(item)
    if kind=='ResourceQuota' and (item.get('apiVersion')!='v1' or item.get('spec')!=namespace_quota()['spec']):raise ValueError('Resource quota drift refused')
    if kind=='Service' and (item['spec'].get('type')!='ClusterIP' or item['spec'].get('externalIPs') or any('nodePort' in p for p in item['spec']['ports'])):raise ValueError('External service refused')
    if kind in ('StatefulSet','Deployment','Job'):
        pod=item['spec']['template']['spec']
        if pod.get('automountServiceAccountToken') is not False or any(pod.get(k) for k in ('hostNetwork','hostPID','hostIPC')):raise ValueError('Host access refused')
        if any('hostPath' in v for v in pod.get('volumes',[])):raise ValueError('Host volume refused')
        if not pod['securityContext'].get('runAsNonRoot'):raise ValueError('Root pod refused')
        for c in pod['containers']:
            security=c['securityContext']
            if security.get('allowPrivilegeEscalation') is not False or security.get('privileged') or security.get('capabilities')!={'drop':['ALL']}:raise ValueError('Privileged container refused')

def validate_existing(desired,current,saved_uid):
    validate(desired)
    if current is None:
        if saved_uid:raise ValueError('Recorded resource missing; recovery required')
        return
    validate(current)
    if current['kind']!=desired['kind'] or current['metadata']['name']!=desired['metadata']['name'] or not saved_uid or current['metadata'].get('uid')!=saved_uid:raise ValueError('Unknown resource refused')


def initializer(api_image):
    if not re.fullmatch(r'resolve-api:k1-[a-z0-9-]+',api_image):raise ValueError('Unapproved local image tag')
    job=workload('Job','initialize-v1',api_image,10001,'256Mi','1',command=['python','/operator/kube_initialize.py'],
        env=[secret('ADMIN_DATABASE_URL','admin-url'),secret('APP_DB_PASSWORD','app'),secret('KC_DB_PASSWORD','identity'),env('PYTHONPATH','/app:/operator')])
    volume(job,'code',{'configMap':{'name':'initialize-code'}},'/operator')
    validate(job);return job

def initialization_code():
    return {'apiVersion':'v1','kind':'ConfigMap','metadata':metadata('initialize-code'),'data':{
        'kube_initialize.py':(ROOT/'infra/kube_initialize.py').read_text(),
        'identity_operator.py':(ROOT/'infra/identity_operator.py').read_text(),
        'kube_seed.py':(ROOT/'scripts/kube_seed.py').read_text()}}
