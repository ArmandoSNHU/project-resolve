CREATE TABLE operator_provisioning (
    tenant_id text PRIMARY KEY REFERENCES organizations(tenant_id),
    issuer text NOT NULL,
    subject text NOT NULL,
    request_hash text NOT NULL CHECK (request_hash ~ '^[0-9a-f]{64}$'),
    created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE operator_provisioning ENABLE ROW LEVEL SECURITY;
ALTER TABLE operator_provisioning FORCE ROW LEVEL SECURITY;
-- No runtime grants or policies: only privileged local operator access.
