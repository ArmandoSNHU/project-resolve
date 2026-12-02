import json
from pathlib import Path
import pytest
from resolve.webhook_config import load_config

def config():return {'database_url':'postgresql://resolve_worker:'+'a'*64+'@postgres:5432/resolve','keys':{'northstar':'b'*64}}

def test_runtime_config_has_fixed_database_role_and_private_signing_material(tmp_path):
 path=tmp_path/'worker.json';path.write_text(json.dumps(config()))
 url,keys=load_config(path,'worker')
 assert url==config()['database_url'] and keys=={'northstar':bytes.fromhex('b'*64)}

@pytest.mark.parametrize('change',[{'database_url':'postgresql://resolve_admin:bad@postgres:5432/resolve'},{'database_url':'postgresql://resolve_worker:'+'a'*64+'@external.example/resolve'},{'keys':{'../other':'b'*64}},{'keys':{'northstar':'short'}},{'extra':True}])
def test_invalid_configuration_is_refused_without_echoing_values(tmp_path,change):
 path=tmp_path/'worker.json';path.write_text(json.dumps({**config(),**change}))
 with pytest.raises(ValueError,match='Invalid webhook runtime configuration'):load_config(path,'worker')

def test_runtime_config_refuses_wrong_role_and_oversized_input(tmp_path):
 path=tmp_path/'worker.json';path.write_text(json.dumps(config()))
 with pytest.raises(ValueError):load_config(path,'receiver')
 path.write_text('x'*65537)
 with pytest.raises(ValueError):load_config(path,'worker')
