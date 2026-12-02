"""Fixed-issuer access-token validation with a bounded signing-key cache."""
import json
import threading
import time
import urllib.request
import jwt

ISSUER='https://localhost:8443/auth/realms/resolve'
JWKS='http://keycloak:8080/auth/realms/resolve/protocol/openid-connect/certs'
class InvalidIdentity(Exception):pass
class IdentityUnavailable(Exception):pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise IdentityUnavailable()

def fetch_keys():
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    with opener.open(JWKS,timeout=2) as response:
        raw=response.read(65537)
        if len(raw)>65536:raise IdentityUnavailable()
        return json.loads(raw)

class Validator:
    def __init__(self,fetch=fetch_keys,clock=time.monotonic,issuer=ISSUER):
        if issuer not in (ISSUER, 'https://localhost:9443/auth/realms/resolve'):
            raise ValueError('Unapproved issuer')
        self.issuer=issuer
        self.fetch=fetch;self.clock=clock;self.keys={};self.expires=0;self.last_attempt=-float('inf');self.lock=threading.Lock()
    def refresh(self):
        now=self.clock()
        if now-self.last_attempt<30:
            if now>=self.expires:raise IdentityUnavailable()
            return
        self.last_attempt=now
        try:
            data=self.fetch();entries=data['keys']
            if not 1<=len(entries)<=16:raise ValueError()
            keys={}
            for item in entries:
                if item.get('kty')!='RSA' or item.get('use')!='sig' or item.get('alg')!='RS256':continue
                kid=item.get('kid')
                if not isinstance(kid,str) or not 1<=len(kid)<=128 or kid in keys:raise ValueError()
                key=jwt.PyJWK.from_dict(item,algorithm='RS256').key
                if key.key_size<2048:raise ValueError()
                keys[kid]=key
            if not keys:raise ValueError()
            self.keys=keys;self.expires=now+300
        except Exception as exc:raise IdentityUnavailable() from None
    def ready(self):
        try:
            with self.lock:
                if self.clock()>=self.expires:self.refresh()
            return True
        except IdentityUnavailable:return False
    def validate(self,token):
        try:
            if not isinstance(token,str) or len(token)>16384:raise InvalidIdentity()
            header=jwt.get_unverified_header(token)
            kid=header.get('kid')
            if header.get('alg')!='RS256' or not isinstance(kid,str) or not 1<=len(kid)<=128 or any(k in header for k in ('jku','x5u')):raise InvalidIdentity()
            with self.lock:
                if self.clock()>=self.expires or kid not in self.keys:self.refresh()
                key=self.keys.get(kid)
            if key is None:raise InvalidIdentity()
            claims=jwt.decode(token,key,algorithms=['RS256'],issuer=self.issuer,audience='resolve-api',leeway=30,
                options={'require':['iss','sub','aud','azp','typ','iat','exp']})
            if claims['azp']!='resolve-web' or claims['typ']!='Bearer' or not isinstance(claims['sub'],str) or not 1<=len(claims['sub'])<=255:raise InvalidIdentity()
            for field in ('iat','exp','nbf'):
                if field in claims and type(claims[field]) is not int:raise InvalidIdentity()
            if claims['exp']<=claims['iat'] or claims['exp']-claims['iat']>120:raise InvalidIdentity()
            return claims
        except IdentityUnavailable:raise
        except (jwt.PyJWTError,ValueError,TypeError,KeyError):raise InvalidIdentity() from None
