import os
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

from resolve.app import create_app
from resolve.config import Settings
from resolve.store import Store


@pytest.fixture
def settings():
    return Settings.from_env()


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as c:
        yield c


def headers(tenant="northstar"):
    return {"Authorization": f"Bearer {os.environ[f'{tenant.upper()}_TOKEN']}"}


def create(client, title="Investigate local webhook"):
    response = client.post('/api/v1/tickets', headers=headers(), json={"title": title, "description": "Synthetic test evidence", "severity": "S2"})
    assert response.status_code == 201
    return response.json()


def test_auth_required(client):
    assert client.get('/api/v1/tickets').status_code == 401
    assert client.get('/api/v1/tickets', headers={"Authorization": "Bearer wrong"}).status_code == 401


def test_header_cannot_change_membership(client):
    response = client.get('/api/v1/me', headers={**headers(), "X-Tenant-ID": "cedar"})
    assert response.json()['tenant_id'] == 'northstar'


def test_ticket_roundtrip_and_tenant_isolation(client):
    ticket = create(client)
    ticket_id = ticket['id']
    assert client.get(f'/api/v1/tickets/{ticket_id}', headers=headers()).json()['title'] == ticket['title']
    assert ticket_id not in [t['id'] for t in client.get('/api/v1/tickets', headers=headers('cedar')).json()]
    assert client.get(f'/api/v1/tickets/{ticket_id}', headers=headers('cedar')).status_code == 404
    assert client.patch(f'/api/v1/tickets/{ticket_id}', headers=headers('cedar'), json={"status": "resolved"}).status_code == 404
    result = client.patch(f'/api/v1/tickets/{ticket_id}', headers=headers(), json={"status": "investigating"})
    assert result.json()['status'] == 'investigating'


@pytest.mark.parametrize('payload', [{"title": " ", "description": "x", "severity": "S2"}, {"title": "x", "severity": "S9"}, {"title": "x" * 161, "severity": "S1"}, {"title": "x", "tenant_id": "cedar"}])
def test_invalid_ticket_rejected(client, payload):
    assert client.post('/api/v1/tickets', headers=headers(), json=payload).status_code == 422


def test_bad_status_and_id_rejected(client):
    ticket = create(client)
    assert client.patch(f"/api/v1/tickets/{ticket['id']}", headers=headers(), json={"status": "invented"}).status_code == 422
    assert client.get('/api/v1/tickets/not-a-uuid', headers=headers()).status_code == 422


def test_persistence_across_app_instances(client, settings):
    ticket = create(client, 'Persistence check')
    with TestClient(create_app(settings)) as second:
        assert second.get(f"/api/v1/tickets/{ticket['id']}", headers=headers()).json()['title'] == 'Persistence check'


def test_runtime_role_rls_without_context(settings, client):
    ticket = create(client)
    with psycopg.connect(settings.database_url) as conn:
        role = conn.execute('SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user').fetchone()
        assert role == (False, False)
        assert conn.execute('SELECT id FROM tickets').fetchall() == []
        conn.execute("SELECT set_config('app.tenant_id', 'cedar', true)")
        assert conn.execute('SELECT id FROM tickets WHERE id=%s', (ticket['id'],)).fetchall() == []
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("INSERT INTO tickets (tenant_id,title,description,severity) VALUES ('northstar','bad','bad','S1')")


def test_health_and_readiness(client):
    assert client.get('/health/live').json()['status'] == 'alive'
    assert client.get('/health/ready').status_code == 200
    services = client.get('/api/v1/services', headers=headers()).json()
    assert {x['name'] for x in services['services']} == {'API', 'PostgreSQL', 'Redis'}
    assert all(x['status'] == 'healthy' for x in services['services'])
    assert 'checked_at' in services


def test_readiness_failure_is_honest(client, monkeypatch):
    monkeypatch.setattr(Store, 'ping', lambda self: False)
    assert client.get('/health/ready').status_code == 503
    assert client.get('/health/live').status_code == 200


def test_bootstrap_off_and_weak_tokens_fail(monkeypatch):
    monkeypatch.setenv('RESOLVE_BOOTSTRAP_ENABLED', 'false')
    with TestClient(create_app(Settings.from_env())) as c:
        assert c.get('/api/v1/me', headers=headers()).status_code == 401
    monkeypatch.setenv('RESOLVE_BOOTSTRAP_ENABLED', 'true')
    monkeypatch.setenv('NORTHSTAR_TOKEN', 'weak')
    with pytest.raises(ValueError):
        Settings.from_env()


def test_api_docs_match_routes(client):
    text = Path('/app/docs/API.md').read_text()
    operations = [(method.upper(), path) for path, methods in client.get('/openapi.json').json()['paths'].items() for method in methods if method in {'get', 'post', 'patch', 'delete', 'put'}]
    for method, path in operations:
        assert f'`{method} {path}`' in text


def test_interactive_docs_not_advertised_until_self_hosted():
    settings = Settings('postgresql://unused', 'redis://unused', False, '', '')
    with TestClient(create_app(settings)) as c:
        assert c.get('/docs').status_code == 404
        assert c.get('/redoc').status_code == 404
        assert c.get('/openapi.json').status_code == 200
