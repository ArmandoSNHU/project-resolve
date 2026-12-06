# API contract

Local ingress: HTTPS Compose https://localhost:8443 and isolated Kubernetes https://localhost:9443; HTTP8088 redirects to Compose. `/api/v1/auth-config` is public and returns only the configured mode. Other API operations require Bearer authentication or the scoped API-key alternative documented below. Bootstrap mode binds the configured token to one tenant. Implemented OIDC mode validates the fixed issuer, RS256 signature, audience and authorized client, then loads active issuer/subject memberships from PostgreSQL on every request. OIDC is active in the retained lab; see [STATE](../STATE.md). Tokens are never part of this document.

| Operation | Response |
|---|---|
| `GET /health/live` | Process liveness; 200 |
| `GET /internal/metrics` | Private container-network Prometheus text metrics; explicitly denied404 at gateways; no customer authentication or sensitive labels; single-process counters reset on restart |
| `GET /health/ready` | Real PostgreSQL and Redis checks; 200 ready or 503 degraded |
| `GET /api/v1/auth-config` | Public authentication mode only; no credentials |
| `GET /api/v1/me` | Bootstrap: token-bound tenant/organization. OIDC: subject, username and active memberships |
| `GET /api/v1/organization` | Persisted profile for token-bound tenant: id, tenant_id, display_name, timezone, default_severity, version, updated_at |
| `PUT /api/v1/organization` | Replace editable configuration using last-read version; 200 saved, 409 stale version |
| `GET /api/v1/onboarding` | Assigned OIDC administrator only; profile, confirmation version and latest acceptance evidence |
| `PUT /api/v1/onboarding/profile` | Confirm strict organization payload and current version atomically; increments version, audits and invalidates acceptance |
| `POST /api/v1/onboarding/accept` | Strict version body; actual dependency checks and persisted pass/fail evidence; 409 if unconfirmed/stale |
| `GET /api/v1/onboarding/handoff` | Current accepted configuration and measured checks; 409 if absent, failed or stale; no exercise credit |
| `GET /api/v1/services` | Actual API/PostgreSQL/Redis status and check timestamp |
| `GET /api/v1/api-keys` | OIDC customer administrator: latest 100 key metadata records, never secrets/hashes |
| `GET /api/v1/integration` | OIDC customer administrator: tenant subscription enabled flag, aggregate delivery counts, latest50 event/status/attempt/result/update metadata and checked_at; no payloads, secrets or receiver health claim |
| `POST /api/v1/api-keys` | OIDC customer administrator: name, scopes and optional ttl_seconds; 201 discloses key once; active limit20 returns409 |
| `DELETE /api/v1/api-keys/{key_id}` | OIDC customer administrator: revoke tenant-owned key; idempotent204 including missing/inaccessible IDs |
| `GET /api/v1/tickets` | Most recent 200 tickets for current tenant |
| `POST /api/v1/tickets` | Create title (1–160 nonblank characters), description (0–4000), severity S1/S2/S3; 201 |
| `GET /api/v1/tickets/{ticket_id}` | UUID lookup; inaccessible or missing ticket returns 404 |
| `PATCH /api/v1/tickets/{ticket_id}` | Set status open/investigating/resolved; inaccessible returns 404 |

FastAPI serves the machine-readable `/openapi.json`. Interactive `/docs` and `/redoc` are disabled until their assets can be self-hosted under the restrictive browser security policy; use the contract here or import OpenAPI into Postman. Validation errors return 422; absent/incorrect credentials return 401; database operation failure returns 503. Mutations reject unknown fields. Ticket lifecycle is not exercise completion: resolving a ticket confers no competency credit. Responses include a generated X-Request-ID and Cache-Control: no-store. Pagination beyond the documented 200-row limit and incident controls remain pending.


Organization PUT requires display_name (1-120 nonblank characters), timezone (UTC/America/Chicago/Europe/London), default_severity (S1/S2/S3) and strict integer version (1-2147483646). Unknown fields are forbidden. Saves increment version and insert an audit event in the same transaction; stale versions return 409 without mutation. Ticket creation uses the organization default when severity is omitted or null. Reporting timezone is stored metadata for future reports. See [configuration workflow](ORGANIZATION_GUIDE.md).


In OIDC mode, `X-Resolve-Tenant` selects only an active assigned membership; multiple memberships require explicit selection (400), and missing/revoked membership returns 403. GET permits all three roles; POST permits customer_member/customer_admin; PATCH permits customer_admin/support_engineer; organization PUT requires customer_admin. Support requests require `X-Resolve-Support-Reason` (10-240 trimmed characters, no control characters) and a successful audit insert before tenant access. Audit failure returns 503. `/me` discovery requires no tenant selection or support reason and returns only the authenticated subject's assignments. OIDC never accepts bootstrap tokens. Cold/expired JWKS fetch failure returns 503; invalid credentials return 401. Identity readiness participates only in OIDC mode.


### Idempotent ticket creation and durable events

API-key implementation deployed in Compose schema9; Kubernetes remains schema6: `X-Resolve-API-Key` is mutually exclusive with Authorization; duplicate key headers400. Keys authenticate only in OIDC mode and authorize ticket list/detail with `tickets:read`, creation with `tickets:write`. Integration creation requires Idempotency-Key (missing400). Other authenticated routes deny keys403. Tenant comes from the key; a conflicting tenant header403. Secrets are generated with 256 random bits, disclosed only by creation, stored as SHA256 hashes and checked for expiry/revocation on every request. Name is1–64 nonblank characters without controls; scopes contains1–2 distinct supported values; ttl_seconds is a strict integer300–7776000, default2592000. Never store credentials in URLs or browser persistent storage. Revocation audits only the first transition. Key ownership is organizational and does not depend on the creator retaining membership.

**Implemented in Compose (schema10); Kubernetes remains schema6:** optional `Idempotency-Key` to `POST /api/v1/tickets`:1-128 ASCII letters/digits or `. _ : -`, no spaces. Duplicate header fields400; invalid values422. Scope is the authenticated issuer/subject plus assigned tenant. Repeating the same key and validated payload returns the original201 response snapshot, even if the ticket later changes. Reusing it for different content returns409. Current authorization is checked on every retry. Without the header, each accepted request creates a new ticket. Keys are stored as SHA256 digests; no raw header logging. Records currently persist for the lab lifetime; retention controls remain pending.

Every new ticket atomically inserts one ticket.created outbox event and its creation audit. Events contain IDs/tenant/severity/status/timestamp only, excluding title/description. Runtime rows enforce tenant RLS; idempotency rows also enforce actor scope. The private worker now sends signed events for explicitly enabled tenant subscriptions to the fixed project receiver; see OPERATIONS.md. Existing tickets are not backfilled. Kubernetes stays on the preceding image/schema until its explicit versioned migration gate is implemented.


## Private request telemetry

Unexpected application exceptions return500 with `Internal service error`; driver/runtime exception text is withheld. Existing database exceptions remain503. Request IDs are server-generated; client-supplied IDs are ignored. JSON request logs contain UTCtime, service/event, requestID, registeredroute template (or unmatched sentinel), normalizedmethod, status and milliseconds until response headers. Headers, cookies, queries, raw paths, payloads and tenant/user IDs are omitted.

Internal metrics use Prometheus text0.0.4, request counter, response-header latency histogram and telemetry starttimestamp. Labels are normalizedmethod, registeredroute and statusclass; no rawclient values. Successful GET scrapes are excluded; failed scrapes remain observable. Counters reset on process restart; deployment currently uses one Uvicorn worker. This is not full-body/stream latency or multiprocess aggregation.
