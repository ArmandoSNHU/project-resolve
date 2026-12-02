# Idempotent ticket/outbox verification — 2026-12-02

Saved draft baseline reproduced98 passing backend tests. Review found migration007's payload comparison CHECK could evaluate NULL for missing/null JSON fields and accept them. New real-PostgreSQL tests failed:2failed/100passed. This matches [PostgreSQL CHECK semantics](https://www.postgresql.org/docs/18/ddl-constraints.html#DDL-CONSTRAINTS-CHECK-CONSTRAINTS). Added migration008 rather than rewriting already-applied test history: exact seven-field payload, required string types, severity/status bounds and coalesce(false). No live malformed events existed. Actor-scope read and runtime deletion-denial tests also pass. Final102passed/1existingwarning.

Earlier draft failures/cleanup are recorded in STATE.md. Live rollout backed up/restored Compose resolve before applying007/008. Existing org/ticket/audit/membership counts3|11|49|7 were identical before/after migration. API rebuild/recreation and web restart passed; OIDC ready true.

Six concurrent identical POSTs all201, one distinct ticket; changed body409, unassigned tenant403. Initial JSON.stringify response comparison differed (raw byte/order comparison is not a semantic JSON comparison). Post-restart comparison of actual fields passed; six additional retries all201, one ID and equal fields. SQL aggregate schema8/events1/idempotency1/creationaudit1. No duplicate ticket/event/audit and no webhook sends. Actual UI captured. Kubernetes remains schema6; newer-schema deployment gate explicitly refused, existing trusted9443 readiness passed.

Limitations: idempotency rows retained for lab lifetime, no worker/receiver/API-key implementation in this layer, no new Kubernetes migration yet, no learner exercise completion.
