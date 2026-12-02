# API contract

Local ingress: HTTPS Compose https://localhost:8443 and isolated Kubernetes https://localhost:9443; HTTP8088 redirects to Compose. `/api/v1/auth-config` is public and returns only the configured mode. Other API operations require Bearer authentication. Bootstrap mode binds the configured token to one tenant. Implemented OIDC mode validates the fixed issuer, RS256 signature, audience and authorized client, then loads active issuer/subject memberships from PostgreSQL on every request. OIDC is active in the retained lab; see [STATE](../STATE.md). Tokens are never part of this document.

| Operation | Response |
|---|---|
| `GET /health/live` | Process liveness; 200 |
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
| `GET /api/v1/tickets` | Most recent 200 tickets for current tenant |
| `POST /api/v1/tickets` | Create title (1–160 nonblank characters), description (0–4000), severity S1/S2/S3; 201 |
| `GET /api/v1/tickets/{ticket_id}` | UUID lookup; inaccessible or missing ticket returns 404 |
| `PATCH /api/v1/tickets/{ticket_id}` | Set status open/investigating/resolved; inaccessible returns 404 |

FastAPI serves the machine-readable `/openapi.json`. Interactive `/docs` and `/redoc` are disabled until their assets can be self-hosted under the restrictive browser security policy; use the contract here or import OpenAPI into Postman. Validation errors return 422; absent/incorrect credentials return 401; database operation failure returns 503. Mutations reject unknown fields. Ticket lifecycle is not exercise completion: resolving a ticket confers no competency credit. Responses include a generated X-Request-ID and Cache-Control: no-store. Pagination beyond the documented 200-row limit, webhook workers and incident controls remain pending.


Organization PUT requires display_name (1-120 nonblank characters), timezone (UTC/America/Chicago/Europe/London), default_severity (S1/S2/S3) and strict integer version (1-2147483646). Unknown fields are forbidden. Saves increment version and insert an audit event in the same transaction; stale versions return 409 without mutation. Ticket creation uses the organization default when severity is omitted or null. Reporting timezone is stored metadata for future reports. See [configuration workflow](ORGANIZATION_GUIDE.md).


In OIDC mode, `X-Resolve-Tenant` selects only an active assigned membership; multiple memberships require explicit selection (400), and missing/revoked membership returns 403. GET permits all three roles; POST permits customer_member/customer_admin; PATCH permits customer_admin/support_engineer; organization PUT requires customer_admin. Support requests require `X-Resolve-Support-Reason` (10-240 trimmed characters, no control characters) and a successful audit insert before tenant access. Audit failure returns 503. `/me` discovery requires no tenant selection or support reason and returns only the authenticated subject's assignments. OIDC never accepts bootstrap tokens. Cold/expired JWKS fetch failure returns 503; invalid credentials return 401. Identity readiness participates only in OIDC mode.


### Idempotent ticket creation and durable events

**Implemented in Compose (schema8); Kubernetes remains schema6:** optional `Idempotency-Key` to `POST /api/v1/tickets`:1-128 ASCII letters/digits or `. _ : -`, no spaces. Duplicate header fields400; invalid values422. Scope is the authenticated issuer/subject plus assigned tenant. Repeating the same key and validated payload returns the original201 response snapshot, even if the ticket later changes. Reusing it for different content returns409. Current authorization is checked on every retry. Without the header, each accepted request creates a new ticket. Keys are stored as SHA256 digests; no raw header logging. Records currently persist for the lab lifetime; retention controls remain pending.

Every new ticket atomically inserts one ticket.created outbox event and its creation audit. Events contain IDs/tenant/severity/status/timestamp only, excluding title/description. Runtime rows enforce tenant RLS; idempotency rows also enforce actor scope. No worker or webhook sends are implemented in this slice. Existing tickets are not backfilled. Kubernetes stays on the preceding image/schema until its explicit versioned migration gate is implemented.
