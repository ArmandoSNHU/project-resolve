CREATE TABLE memberships (
 issuer text NOT NULL, subject text NOT NULL, tenant_id text NOT NULL REFERENCES organizations(tenant_id),
 role text NOT NULL CHECK (role IN ('customer_member','customer_admin','support_engineer')),
 active boolean NOT NULL DEFAULT true, PRIMARY KEY (issuer,subject,tenant_id)
);
ALTER TABLE memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE memberships FORCE ROW LEVEL SECURITY;
CREATE POLICY subject_scope ON memberships FOR SELECT USING (issuer=current_setting('app.issuer',true) AND subject=current_setting('app.subject',true));
GRANT SELECT ON memberships TO resolve_app;
ALTER TABLE audit_events ADD COLUMN actor_issuer text NOT NULL DEFAULT coalesce(nullif(current_setting('app.actor_issuer',true),''),'legacy-bootstrap');
ALTER TABLE audit_events ADD COLUMN actor_subject text NOT NULL DEFAULT coalesce(nullif(current_setting('app.actor_subject',true),''),'legacy-bootstrap');
ALTER TABLE audit_events ADD COLUMN actor_role text NOT NULL DEFAULT coalesce(nullif(current_setting('app.actor_role',true),''),'bootstrap');
CREATE TABLE support_access_events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 tenant_id text NOT NULL, actor_issuer text NOT NULL, actor_subject text NOT NULL,
 request_id uuid NOT NULL, action text NOT NULL, reason text NOT NULL CHECK (length(reason) BETWEEN 10 AND 240),
 created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE support_access_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE support_access_events FORCE ROW LEVEL SECURITY;
CREATE POLICY support_tenant_scope ON support_access_events USING (tenant_id=current_setting('app.tenant_id',true)) WITH CHECK (tenant_id=current_setting('app.tenant_id',true));
GRANT INSERT ON support_access_events TO resolve_app;
GRANT USAGE ON SEQUENCE support_access_events_id_seq TO resolve_app;
