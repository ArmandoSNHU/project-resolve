CREATE TABLE IF NOT EXISTS schema_migrations (version integer PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS tickets (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id text NOT NULL CHECK (tenant_id IN ('northstar','cedar')),
    title text NOT NULL CHECK (length(trim(title)) BETWEEN 1 AND 160),
    description text NOT NULL DEFAULT '',
    severity text NOT NULL CHECK (severity IN ('S1','S2','S3')),
    status text NOT NULL DEFAULT 'open' CHECK (status IN ('open','investigating','resolved')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS tickets_tenant_created ON tickets(tenant_id,created_at DESC);
CREATE TABLE IF NOT EXISTS audit_events (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tenant_id text NOT NULL,
    action text NOT NULL,
    resource_id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE tickets ENABLE ROW LEVEL SECURITY;
ALTER TABLE tickets FORCE ROW LEVEL SECURITY;
ALTER TABLE audit_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_events FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_scope ON tickets;
CREATE POLICY tenant_scope ON tickets USING (tenant_id=current_setting('app.tenant_id',true)) WITH CHECK (tenant_id=current_setting('app.tenant_id',true));
DROP POLICY IF EXISTS tenant_scope ON audit_events;
CREATE POLICY tenant_scope ON audit_events USING (tenant_id=current_setting('app.tenant_id',true)) WITH CHECK (tenant_id=current_setting('app.tenant_id',true));
GRANT USAGE ON SCHEMA public TO resolve_app;
GRANT SELECT, INSERT, UPDATE ON tickets TO resolve_app;
GRANT SELECT, INSERT ON audit_events TO resolve_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO resolve_app;
INSERT INTO schema_migrations(version) VALUES (1) ON CONFLICT DO NOTHING;
