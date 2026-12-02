CREATE TABLE onboarding_state (
    tenant_id text PRIMARY KEY REFERENCES organizations(tenant_id),
    confirmed_version integer NOT NULL CHECK (confirmed_version > 0),
    accepted_version integer,
    accepted boolean NOT NULL DEFAULT false,
    checks jsonb,
    checked_at timestamptz,
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (NOT accepted OR (accepted_version IS NOT NULL AND accepted_version=confirmed_version AND checks IS NOT NULL AND checked_at IS NOT NULL))
);
ALTER TABLE onboarding_state ENABLE ROW LEVEL SECURITY;
ALTER TABLE onboarding_state FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON onboarding_state USING (tenant_id=current_setting('app.tenant_id',true)) WITH CHECK (tenant_id=current_setting('app.tenant_id',true));
GRANT SELECT,INSERT,UPDATE ON onboarding_state TO resolve_app;
