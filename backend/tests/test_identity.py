import json
import time
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from resolve.identity import Validator, InvalidIdentity, IdentityUnavailable, ISSUER

@pytest.fixture
def fixture():
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    jwk=json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
    jwk.update(kid='one',use='sig',alg='RS256')
    now=int(time.time())
    claims={'iss':ISSUER,'sub':'subject-one','aud':'resolve-api','azp':'resolve-web','typ':'Bearer','iat':now,'exp':now+120}
    return key,jwk,claims

def token(fixture,**changes):
    key,jwk,claims=fixture
    return jwt.encode({**claims,**changes},key,algorithm='RS256',headers={'kid':jwk['kid']})

def test_valid_access_token(fixture):
    v=Validator(fetch=lambda:{'keys':[fixture[1]]})
    assert v.validate(token(fixture))['sub']=='subject-one'

@pytest.mark.parametrize('changes',[{'iss':'https://wrong'},{'aud':'other'},{'azp':'other'},{'typ':'ID'},{'sub':''},{'exp':0},{'iat':True},{'exp':'9999999999'},{'nbf':True},{'nbf':9999999999},{'iat':9999999999}])
def test_invalid_claims(fixture,changes):
    with pytest.raises(InvalidIdentity):Validator(fetch=lambda:{'keys':[fixture[1]]}).validate(token(fixture,**changes))

def test_wrong_signature_and_algorithm(fixture):
    v=Validator(fetch=lambda:{'keys':[fixture[1]]})
    for encoded in [jwt.encode(fixture[2],'a'*40,algorithm='HS256',headers={'kid':'one'}),token((rsa.generate_private_key(public_exponent=65537,key_size=2048),fixture[1],fixture[2])), 'malformed']:
        with pytest.raises(InvalidIdentity):v.validate(encoded)

def test_cache_outage_rotation_cooldown_and_recovery(fixture):
    tick=[0];calls=[];available=[True]
    def fetch():
        calls.append(tick[0])
        if not available[0]:raise OSError('outage')
        return {'keys':[fixture[1]]}
    v=Validator(fetch=fetch,clock=lambda:tick[0])
    v.validate(token(fixture));available[0]=False
    tick[0]=299;v.validate(token(fixture));assert len(calls)==1
    tick[0]=301
    with pytest.raises(IdentityUnavailable):v.validate(token(fixture))
    assert not v.ready()
    available[0]=True;tick[0]=332
    assert v.ready();assert v.validate(token(fixture))['sub']=='subject-one'
    other={**fixture[1],'kid':'rotated'}
    encoded=token((fixture[0],other,fixture[2]))
    with pytest.raises(InvalidIdentity):v.validate(encoded)
    fixture[1]['kid']='rotated';tick[0]=363
    assert v.validate(encoded)['sub']=='subject-one'

def test_jwks_limits_and_cold_outage(fixture):
    for keys in [[],[fixture[1]]*17,[fixture[1],fixture[1]]]:
        with pytest.raises(IdentityUnavailable):Validator(fetch=lambda:{'keys':keys}).validate(token(fixture))
    def failed():raise OSError('offline')
    with pytest.raises(IdentityUnavailable):Validator(fetch=failed).validate(token(fixture))


def test_selected_local_issuer_never_accepts_other_deployment(fixture):
    other='https://localhost:9443/auth/realms/resolve'
    cluster=Validator(fetch=lambda:{'keys':[fixture[1]]},issuer=other)
    assert cluster.validate(token(fixture,iss=other))['iss']==other
    with pytest.raises(InvalidIdentity):cluster.validate(token(fixture))
    with pytest.raises(InvalidIdentity):Validator(fetch=lambda:{'keys':[fixture[1]]}).validate(token(fixture,iss=other))
    with pytest.raises(ValueError):Validator(issuer='https://unrelated.invalid/auth/realms/resolve')


def test_public_origin_configuration_is_bounded(monkeypatch):
    from resolve.config import Settings
    monkeypatch.setenv('RESOLVE_PUBLIC_ORIGIN','https://localhost:9443')
    assert Settings.from_env().public_origin=='https://localhost:9443'
    for origin in ['http://localhost:9443','https://localhost:9443/','https://unrelated.invalid','https://localhost:9443.evil.invalid']:
        monkeypatch.setenv('RESOLVE_PUBLIC_ORIGIN',origin)
        with pytest.raises(ValueError):Settings.from_env()
