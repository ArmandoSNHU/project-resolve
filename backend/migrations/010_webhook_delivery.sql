DO $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='resolve_worker') THEN CREATE ROLE resolve_worker NOLOGIN; END IF;
 IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='resolve_receiver') THEN CREATE ROLE resolve_receiver NOLOGIN; END IF;
END $$;
ALTER ROLE resolve_worker NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE NOINHERIT;
ALTER ROLE resolve_receiver NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE NOINHERIT;
CREATE TABLE webhook_subscriptions (
 tenant_id text PRIMARY KEY REFERENCES organizations(tenant_id),
 enabled boolean NOT NULL DEFAULT false, updated_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE webhook_subscriptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE webhook_subscriptions FORCE ROW LEVEL SECURITY;
CREATE POLICY subscription_tenant ON webhook_subscriptions TO resolve_app USING(tenant_id=current_setting('app.tenant_id',true)) WITH CHECK(tenant_id=current_setting('app.tenant_id',true));
CREATE POLICY subscription_worker ON webhook_subscriptions FOR SELECT TO resolve_worker USING(true);
GRANT SELECT,INSERT ON webhook_subscriptions TO resolve_app;
GRANT UPDATE(enabled,updated_at) ON webhook_subscriptions TO resolve_app;
GRANT SELECT ON webhook_subscriptions TO resolve_worker;
ALTER TABLE outbox_events ADD CONSTRAINT outbox_tenant_event UNIQUE(tenant_id,id);
CREATE POLICY outbox_worker_read ON outbox_events FOR SELECT TO resolve_worker USING(true);
GRANT SELECT ON outbox_events TO resolve_worker;
CREATE TABLE webhook_deliveries (
 event_id uuid PRIMARY KEY, tenant_id text NOT NULL,
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','inflight','delivered','dead')),
 attempts integer NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 5),
 next_attempt_at timestamptz NOT NULL DEFAULT now(),
 lease_token uuid, lease_until timestamptz,
 last_result text CHECK(last_result IN ('accepted','timeout','network_error','lease_expired') OR last_result ~ '^http_[1-5][0-9]{2}$'),
 created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
 FOREIGN KEY(tenant_id,event_id) REFERENCES outbox_events(tenant_id,id),
 CHECK((status='inflight' AND lease_token IS NOT NULL AND lease_until IS NOT NULL) OR (status<>'inflight' AND lease_token IS NULL AND lease_until IS NULL))
);
CREATE INDEX webhook_pending ON webhook_deliveries(status,next_attempt_at);
ALTER TABLE webhook_deliveries ENABLE ROW LEVEL SECURITY;
ALTER TABLE webhook_deliveries FORCE ROW LEVEL SECURITY;
CREATE POLICY delivery_worker ON webhook_deliveries TO resolve_worker USING(true) WITH CHECK(true);
CREATE POLICY delivery_customer_read ON webhook_deliveries FOR SELECT TO resolve_app USING(tenant_id=current_setting('app.tenant_id',true));
GRANT SELECT,INSERT ON webhook_deliveries TO resolve_worker;
GRANT UPDATE(status,attempts,next_attempt_at,lease_token,lease_until,last_result,updated_at) ON webhook_deliveries TO resolve_worker;
GRANT SELECT ON webhook_deliveries TO resolve_app;
CREATE TABLE webhook_receipts (
 event_id uuid PRIMARY KEY, tenant_id text NOT NULL REFERENCES organizations(tenant_id),
 body_hash text NOT NULL CHECK(body_hash ~ '^[0-9a-f]{64}$'),
 received_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE webhook_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE webhook_receipts FORCE ROW LEVEL SECURITY;
CREATE POLICY receipt_receiver ON webhook_receipts TO resolve_receiver USING(true) WITH CHECK(true);
GRANT SELECT,INSERT ON webhook_receipts TO resolve_receiver;
