-- Permit operator-provisioned synthetic tenants; preserve all existing rows and RLS.
ALTER TABLE organizations DROP CONSTRAINT organizations_tenant_id_check;
ALTER TABLE organizations ADD CONSTRAINT organizations_tenant_id_check
    CHECK (tenant_id ~ '^[a-z][a-z0-9-]{1,47}$');
ALTER TABLE tickets DROP CONSTRAINT tickets_tenant_id_check;
ALTER TABLE tickets ADD CONSTRAINT tickets_tenant_id_fkey
    FOREIGN KEY (tenant_id) REFERENCES organizations(tenant_id) ON DELETE RESTRICT;
-- No new application-role grants: only the privileged local operator creates tenants.
