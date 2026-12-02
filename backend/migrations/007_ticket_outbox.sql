ALTER TABLE tickets ADD CONSTRAINT tickets_tenant_id_unique UNIQUE(tenant_id,id);
CREATE TABLE outbox_events (
 id uuid PRIMARY KEY, tenant_id text NOT NULL REFERENCES organizations(tenant_id),
 ticket_id uuid NOT NULL, event_type text NOT NULL CHECK(event_type='ticket.created'),
 payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),
 created_at timestamptz NOT NULL DEFAULT now(),
 FOREIGN KEY(tenant_id,ticket_id) REFERENCES tickets(tenant_id,id),
 UNIQUE(ticket_id,event_type),
 CHECK(payload->>'event_id'=id::text AND payload->>'tenant_id'=tenant_id AND payload->>'ticket_id'=ticket_id::text AND payload->>'event_type'=event_type)
);
CREATE INDEX outbox_created ON outbox_events(created_at,id);
ALTER TABLE outbox_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE outbox_events FORCE ROW LEVEL SECURITY;
CREATE POLICY outbox_tenant ON outbox_events USING(tenant_id=current_setting('app.tenant_id',true)) WITH CHECK(tenant_id=current_setting('app.tenant_id',true));
GRANT SELECT,INSERT ON outbox_events TO resolve_app;
CREATE TABLE ticket_idempotency (
 tenant_id text NOT NULL REFERENCES organizations(tenant_id), actor_issuer text NOT NULL, actor_subject text NOT NULL,
 key_hash text NOT NULL CHECK(key_hash ~ '^[0-9a-f]{64}$'), request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 ticket_id uuid NOT NULL, response jsonb NOT NULL CHECK(jsonb_typeof(response)='object'),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(tenant_id,actor_issuer,actor_subject,key_hash),
 FOREIGN KEY(tenant_id,ticket_id) REFERENCES tickets(tenant_id,id)
);
ALTER TABLE ticket_idempotency ENABLE ROW LEVEL SECURITY;
ALTER TABLE ticket_idempotency FORCE ROW LEVEL SECURITY;
CREATE POLICY idempotency_actor ON ticket_idempotency USING(
 tenant_id=current_setting('app.tenant_id',true) AND actor_issuer=current_setting('app.actor_issuer',true) AND actor_subject=current_setting('app.actor_subject',true)
) WITH CHECK(
 tenant_id=current_setting('app.tenant_id',true) AND actor_issuer=current_setting('app.actor_issuer',true) AND actor_subject=current_setting('app.actor_subject',true)
);
GRANT SELECT,INSERT ON ticket_idempotency TO resolve_app;
