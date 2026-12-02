CREATE TABLE integration_keys (
 id uuid PRIMARY KEY, tenant_id text NOT NULL REFERENCES organizations(tenant_id),
 name text NOT NULL CHECK(length(btrim(name)) BETWEEN 1 AND 64),
 secret_hash text NOT NULL CHECK(secret_hash ~ '^[0-9a-f]{64}$'),
 scopes text[] NOT NULL CHECK(cardinality(scopes) BETWEEN 1 AND 2 AND scopes <@ ARRAY['tickets:read','tickets:write']::text[]),
 created_at timestamptz NOT NULL DEFAULT now(), expires_at timestamptz NOT NULL,
 revoked_at timestamptz, created_by_issuer text NOT NULL, created_by_subject text NOT NULL,
 CHECK(expires_at>created_at AND expires_at<=created_at+interval '90 days')
);
CREATE INDEX integration_keys_tenant ON integration_keys(tenant_id,created_at);
ALTER TABLE integration_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE integration_keys FORCE ROW LEVEL SECURITY;
CREATE POLICY key_read ON integration_keys FOR SELECT USING(
 tenant_id=current_setting('app.tenant_id',true) OR id::text=current_setting('app.integration_key_id',true));
CREATE POLICY key_insert ON integration_keys FOR INSERT WITH CHECK(tenant_id=current_setting('app.tenant_id',true));
CREATE POLICY key_revoke ON integration_keys FOR UPDATE USING(tenant_id=current_setting('app.tenant_id',true)) WITH CHECK(tenant_id=current_setting('app.tenant_id',true));
GRANT SELECT,INSERT ON integration_keys TO resolve_app;
GRANT UPDATE(revoked_at) ON integration_keys TO resolve_app;
