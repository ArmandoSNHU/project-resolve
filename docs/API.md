# Phase 1 API contract

Local ingress: http://127.0.0.1:8088. All `/api/v1` operations require `Authorization: Bearer <local token>` with explicitly enabled bootstrap mode. Tenant membership comes from the token, never a client header. Tokens stay local and are not part of this document. Keycloak remains Phase 2.

| Operation | Response |
|---|---|
| `GET /health/live` | Process liveness; 200 |
| `GET /health/ready` | Real PostgreSQL and Redis checks; 200 ready or 503 degraded |
| `GET /api/v1/me` | Token-bound tenant and synthetic organization |
| `GET /api/v1/organization` | Persisted profile for token-bound tenant: id, tenant_id, display_name, timezone, default_severity, version, updated_at |
| `PUT /api/v1/organization` | Replace editable configuration using last-read version; 200 saved, 409 stale version |
| `GET /api/v1/services` | Actual API/PostgreSQL/Redis status and check timestamp |
| `GET /api/v1/tickets` | Most recent 200 tickets for current tenant |
| `POST /api/v1/tickets` | Create title (1–160 nonblank characters), description (0–4000), severity S1/S2/S3; 201 |
| `GET /api/v1/tickets/{ticket_id}` | UUID lookup; inaccessible or missing ticket returns 404 |
| `PATCH /api/v1/tickets/{ticket_id}` | Set status open/investigating/resolved; inaccessible returns 404 |

FastAPI serves the machine-readable `/openapi.json`. Interactive `/docs` and `/redoc` are disabled until their assets can be self-hosted under the restrictive browser security policy; use the contract here or import OpenAPI into Postman. Validation errors return 422; absent/incorrect credentials return 401; database operation failure returns 503. Mutations reject unknown fields. Ticket lifecycle is not exercise completion: resolving a ticket confers no competency credit. Responses include a generated X-Request-ID and Cache-Control: no-store. Phase 1 has no pagination beyond the documented 200-row limit, enterprise identity, webhook worker or incident controls.


Organization PUT requires display_name (1-120 nonblank characters), timezone (UTC/America/Chicago/Europe/London), default_severity (S1/S2/S3) and strict integer version (1-2147483646). Unknown fields are forbidden. Saves increment version and insert an audit event in the same transaction; stale versions return 409 without mutation. Ticket creation uses the organization default when severity is omitted or null. Reporting timezone is stored metadata for future reports. See [configuration workflow](ORGANIZATION_GUIDE.md).
