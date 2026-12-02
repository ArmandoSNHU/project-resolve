CREATE TABLE organizations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id text NOT NULL UNIQUE CHECK (tenant_id IN ('northstar','cedar')),
    display_name text NOT NULL CHECK (length(trim(display_name)) BETWEEN 1 AND 120),
    timezone text NOT NULL DEFAULT 'UTC' CHECK (timezone IN ('UTC','America/Chicago','Europe/London')),
    default_severity text NOT NULL DEFAULT 'S3' CHECK (default_severity IN ('S1','S2','S3')),
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    updated_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO organizations(tenant_id,display_name) VALUES ('northstar','Northstar Parts'),('cedar','Cedar Services');
ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE organizations FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON organizations USING (tenant_id=current_setting('app.tenant_id',true)) WITH CHECK (tenant_id=current_setting('app.tenant_id',true));
GRANT SELECT ON organizations TO resolve_app;
GRANT UPDATE (display_name,timezone,default_severity,version,updated_at) ON organizations TO resolve_app;
