# Phase3 integrations design

Implement the existing roadmap under full-auto authorization. End condition: tenant-scoped API-key requests and idempotent ticket creation; atomic durable ticket-event outbox; local signed webhook delivery with durable receiver deduplication; actual retry/dead-letter/recovery checks; browser/operator evidence and Postman acceptance. Preserve all retained credentials, certificates and datasets. No public destinations or external sends.

## Incremental slices

1. Durable ticket request idempotency and transactional outbox. Optional bounded Idempotency-Key on existing ticket creation, required later for API-key writes. Scope by tenant and authenticated principal. Canonical payload digest; same key/body returns original response, conflicting body409. Insert ticket/audit/event/idempotency atomically. RLS and real PostgreSQL concurrent/retry/rollback tests. Event payload contains only stable synthetic IDs, tenant, type, severity/status and timestamp; no free-text descriptions or credentials. Existing clients without keys keep normal creation behavior.
2. API-key management by assigned OIDC customer admins. High-entropy secrets returned once, hash-only storage, explicit read/write ticket scopes, expiry and revocation. API-key authentication must never grant organization/onboarding/key-management/support authority or select a tenant from an unverified header. Ambiguous credentials refuse. Audit changes; bounded listing never returns secret/hash. Browser keeps displayed credentials in memory only.
3. Fixed local webhook subscription and worker/receiver. Only a project-owned receiver destination is selectable; no arbitrary URL or redirects, DNS rebinding inputs or external delivery. Worker has separate non-superuser/non-BYPASSRLS database role limited to delivery rows. Receiver has its own limited durable receipt storage role. Stable separate runtime secrets are generated once and excluded from Git; no API process access to the signing secret.
4. Worker claims use bounded leases and SKIP LOCKED; network sends occur outside transactions. HMAC-SHA256 over a versioned timestamp/event-ID/body envelope; fixed-size parsing, constant-time comparison, bounded clock skew and durable event-ID/body-hash deduplication. Replay of an identical valid event yields acknowledgment without a second side effect; changed payload under an existing ID refuses. At-least-once delivery is explicit. Retry backoff/attempt cap/dead-letter state are durable; scoped manual redelivery preserves event identity. Timeout/status-only failure recording; never raw remote bodies/headers.
5. Integration UI and Postman acceptance; failure/reset adapters stay confined to local receiver. Compose first, then Kubernetes versioned migration/workload parity. K2-K4 evolve with diagnostics/telemetry/delivery; do not silently modify initialize-v1 or reset the existing cluster.

## Safety and acceptance

Build dry-run/capability checks before enabling the worker send path. Local fixture HTTP delivery is within the authorized project; no email/Telegram/cloud destinations. No newly downloaded models/runtimes or paid services. Reuse pinned Python/FastAPI/PostgreSQL and standard-library cryptography/networking where sufficient. Record any additional version selection before installing.

Required tests: concurrent identical create produces one ticket/event/audit; conflicting retry409; different tenant/principal isolation; transaction rollback emits nothing; API key hash/expiry/revoke/scope; no secret-bearing responses except one-time create; forged/stale/changed/replayed signatures; no redirects/arbitrary targets; worker lease recovery, transient retries, exhaustion and reset; restart persistence. Live collection and screenshots must reflect actual results. Build failures are not learner exercises. Each verified slice updates operational/security/test evidence and is committed/pushed sequentially.

Decisions to resolve during the relevant slice: exact key endpoint/credential header contract, retention bounds, worker and receiver schema/health details. Do not invent implemented behavior from this design.


### API-key slice decisions

GET/POST /api/v1/api-keys and DELETE /api/v1/api-keys/{key_id}, assigned OIDC customer-admin only. Explicit X-Resolve-API-Key header, mutually exclusive with Authorization; duplicate credentials refused. Only GET ticket list/detail and POST ticket creation; exact tickets:read/tickets:write scopes. Writes require Idempotency-Key. Key token uses random UUID ID plus256-bit random secret, hash-only storage; one-time POST disclosure. TTL300seconds through90days, default30days, maximum20 active keys per tenant, list bounded100. Keys belong to the organization independently of their creating user's later membership; revocation/expiry checked on every request. Runtime may only insert/read and update revoked_at; no secret/scope/expiry rewrite. No browser persistent storage or request/body logging.


### Webhook v1 contract

Fixed destination http://webhook-receiver:8090/events on a private project network. The envelope signs exact body bytes as `resolve.v1\n<10-digit timestamp>\n<canonical event UUID>\n<body>` using HMAC-SHA256; headers X-Resolve-Event-ID, X-Resolve-Timestamp, X-Resolve-Signature (`v1=<64 lowercase hex>`). Receiver rejects duplicate required headers, clock skew over300seconds, oversized bodies over4096bytes, duplicate JSON keys, unknown/missing event fields, invalid UUIDs/tenant/severity/status/time and wrong signatures. Payload is the existing minimal ticket.created event. Signing secrets remain per-tenant and separate from API keys. The first protocol slice performs no network I/O and creates no runtime secrets.
