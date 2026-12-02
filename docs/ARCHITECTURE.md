# Architecture proposal

Optional Linux Operations: the `tools` profile adds a one-shot, non-root Debian diagnostic container on the internal data network only. It publishes no ports and has no host mounts or lab credentials. See [Linux Operations](LINUX_OPERATIONS.md) for network vantage, command limits and evidence. This is separate from the application path and is not a full Linux VM.


This document describes the target architecture. The Phase 1 core is now implemented locally: NGINX/React, FastAPI, PostgreSQL and Redis on loopback HTTP 8088. Identity/TLS, worker/integrations, observability and incident adapters below remain planned. Current executable interfaces are documented in [API.md](API.md), and actual results in [VERIFICATION.md](VERIFICATION.md). Requirements are in [PROJECT_SPEC.md](../PROJECT_SPEC.md).

Phase 1 deviation: explicit local bootstrap tokens map to two fixed synthetic tenants until Keycloak and organization onboarding land. No client header can change membership. The runtime DB role is non-owning with transaction-local RLS context. The initial configuration slice now supports persisted organization profiles and audited versioned updates; enterprise onboarding remains Phase 2. Hosted dashboard builds are demo-only and refuse credential-bearing live requests; live API access currently requires the same-origin local dashboard.

## Approach and tradeoffs

Use a modular FastAPI application plus a separate background worker, with React served by NGINX and infrastructure services in Docker Compose. This provides real request, database, identity and asynchronous-delivery boundaries while keeping debugging feasible on one host.

A microservice per feature would add independent migrations, contracts and deployments before the core workflows exist. A single process with mocked dependencies would be cheaper but would not satisfy the requirement for genuine integrations and failures. Compose with real dependencies is the recommended middle ground. Kubernetes and a separate bot framework are outside scope.

## Topology

All names below are proposed Compose service names. Only NGINX publishes normal application ports. Optional operator interfaces bind explicitly to `127.0.0.1`; they are not customer-facing.

```mermaid
flowchart LR
  B[Local browser / Postman] -->|loopback 8443 TLS| N[NGINX + React]
  N -->|edge network| A[FastAPI]
  N -->|edge network /auth| K[Keycloak]
  A -->|data network| P[(PostgreSQL)]
  K -->|identity database| P
  A --> R[(Redis)]
  W[Worker] --> P
  W --> R
  W -->|lab network| F[Fault proxy / local webhook receiver]
  D[Diagnostic runner] -->|allowlisted lab targets| F
  A --> O[OTel collector]
  W --> O
  N --> L[Project log volume]
  L --> O
  O --> LK[Loki]
  O --> T[Tempo trace storage]
  M[Prometheus] -->|scrape| A
  M -->|scrape| O
  G[Grafana] --> M
  G --> LK
  G --> T
```

| Service | Responsibility | Internal port intent | Host exposure intent |
|---|---|---|---|
| nginx | React assets, API/auth proxy, TLS, request IDs | 8080 HTTP / 8443 TLS | 127.0.0.1:8088 → HTTP; 127.0.0.1:8443 → TLS |
| api | Tenant APIs, tickets, onboarding, audit, exercise records | 8000 | None |
| worker | Outbox delivery, bounded retries, validation jobs | None | None |
| postgres | Separate application and Keycloak databases/users | 5432 | None |
| redis | Ephemeral cache, rate limits, worker wakeups | 6379 | None |
| keycloak | OIDC identity and SAML identity brokering | 8080 | Through NGINX only |
| receiver / fault-proxy / diagnostics | Local integrations and reproducible faults | Adapter-specific | None |
| otel-collector | OTLP ingest, redaction and export; project log tailing | 4317/4318 | None |
| prometheus | Metrics storage and rules | 9090 | Optional operator profile 127.0.0.1:9091 |
| grafana | Operator dashboards | 3000 | Optional operator profile 127.0.0.1:3001 |
| loki / tempo | Log / trace retention | 3100 / 3200 | None |

Networks: `edge` joins proxy/API/identity; `data` joins API/worker/PostgreSQL/Redis; `identity-data` joins Keycloak/PostgreSQL; `lab` joins worker/receiver/fault targets/diagnostic runner; `telemetry` joins producers and observability services. Use internal networks for data, identity-data, lab and telemetry, no external networks or host network mode. Keycloak uses its own database credentials across identity-data. No Docker socket mounts. Network membership is an additional boundary, not authorization. Containers discover services by stable service names, as described in [Docker Compose networking](https://docs.docker.com/compose/how-tos/networking/).

## GitHub Pages dashboard target

Build one React/TypeScript interface with a static artifact suitable for GitHub Pages and local NGINX hosting. Keep API access behind a typed client with configurable base URL; separate clearly labeled demo fixtures from live data. Account for the `/project-resolve/` project-site base path, asset URLs and static-host navigation from the outset. Test direct navigation and refresh under that prefix before release.

The intended interface is a high-tech operations dashboard: service health overview, interactive topology, ticket workspace, integration delivery timeline, diagnostic evidence, incident controls and competency progress. Prefer useful hierarchy, keyboard navigation, responsive layouts and reduced-motion support over decorative effects. Final visual design is still to be developed.

GitHub Pages is the frontend delivery target; FastAPI, databases, identity and telemetry remain separate lab services. The public portfolio mode must work without Aurora running and mark every fixture as demo data. Live mode must show explicit disconnected/stale/error states and never silently substitute demo values. No credentials, instructor solutions or private evidence may enter the static bundle.

Before enabling a Pages-to-lab connection, validate browser HTTPS/private-network restrictions, trusted TLS, exact allowed origins, OIDC redirect/issuer configuration and reachability from the actual client device. A visitor's localhost is not Aurora. Choose and test an authorized private-access design; do not expose the API publicly or weaken TLS/CORS to make the demo work. Pages may offer an explicit link to the private local dashboard if direct browser access is unsuitable. Starting Docker or injecting faults still requires the authorized local control path; a static page cannot independently start the host lab.

## Identity and tenant isolation

Use OIDC authorization code with PKCE for the browser. Prefer short-lived access tokens in memory, exact redirect URIs and no tokens in local storage or logs. Validate JWT signature, algorithm allowlist, issuer, audience and expiry on every API request. Keycloak authenticates users; application membership determines tenant access.

Use one application realm initially. Roles: customer member, customer administrator, support engineer and instructor. Support access requires explicit tenant assignment and an audited reason; instructor privileges are separate. An organization selector is a requested context, never authority. Reject access unless authenticated membership allows the selected organization. Audit role, membership, configuration and support-access changes.

Proposed browser issuer: `https://localhost:8443/auth/realms/resolve`. Server-side token validation uses the same issuer string but a separately configured internal JWKS endpoint; do not discover localhost from inside a container. Validate this distinction in Phase 2 tests. NGINX overwrites forwarded headers, restricts identity admin paths to the operator workflow and proxies `/auth` consistently. See [Keycloak reverse proxy guidance](https://www.keycloak.org/server/reverseproxy). Use a project-generated local CA/certificate; installing trust in a host/browser requires explicit authorization. API probes can use a CA file without changing host trust. Never globally disable certificate verification.

Every tenant-owned row has `tenant_id`. Foreign keys and uniqueness constraints include the tenant where relevant. Apply query scoping plus PostgreSQL row-level security. The runtime role must not own tables, be superuser, or have BYPASSRLS. Set transaction-local tenant context and clear it through transaction completion; test pooled connections for context leakage. Migration credentials are separate. RLS has owner/superuser exceptions, so policies alone are insufficient: see [PostgreSQL row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html).

## Data and API boundaries

Core entities: organization, user membership, onboarding checklist, configuration revision, ticket/comment, integration/API credential, outbox event, delivery attempt, audit event, exercise definition/version, exercise run, evidence artifact and competency assessment. Keycloak stores identity records in its own database. Redis is never the sole source of ticket, event or exercise history.

Proposed API families: `/api/v1/organizations`, `/memberships`, `/onboarding`, `/tickets`, `/integrations`, `/deliveries`, `/diagnostics`, `/exercises`, `/runs`, `/knowledge`; health at `/health/live` and `/health/ready`. These are design names, not an existing endpoint inventory. Generate OpenAPI and a docs-as-contract test from actual routes when implemented.

REST behavior: structured errors with correlation IDs; cursor pagination; explicit validation; idempotency keys on create/delivery operations; optimistic concurrency on configuration. Audit writes and redact secrets. API keys are tenant-scoped, least-privilege, revocable and stored as hashes; show plaintext only once at creation.

## Webhooks and diagnostics

Persist domain changes and outbox events in one PostgreSQL transaction. Worker claims jobs with bounded leases, retries using backoff/jitter and sends HMAC-signed payloads with timestamps/event IDs to the local receiver. Persist attempts and dead letters. Receiver verifies signature/time window and deduplicates event IDs. This is at-least-once delivery; do not promise exactly-once transport.

Allow destinations only from a registry of project services and ports. Validate redirects and DNS resolutions; no arbitrary URL, shell, host path or IP input. No access to cloud metadata, host loopback from a container, external hosts or unrelated Compose networks. Shell probes use argument arrays, limits and timeouts. Diagnostic artifacts record vantage point, target ID, timestamps, tool version and exit code, never credentials.

## Observability

Instrument actual HTTP/DB/worker operations with OTel; propagate trace context into outbox deliveries. The collector is a telemetry pipeline, with local Tempo proposed for trace retention; see [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/). Prometheus stores metrics; Loki stores structured logs; Grafana correlates them.

Application logs use JSON and trace/request IDs. NGINX and identity logs go to bounded project-owned files/volumes readable by the collector; the collector gets no host-wide logs or Docker socket. Verify exact receiver/exporter support against pinned versions. Redact authorization headers, cookies, passwords, signatures and payload secrets before export. Keep tenant/user IDs out of unbounded metric labels. Operator dashboards are privileged; customers cannot query raw cross-tenant telemetry.

Targets, not measured results: 72-hour telemetry retention, 5 GiB initial telemetry storage budget, and bounded rotation for log files. Empty dashboards show no data, not seeded measurements. Measure request latency/error rate/queue age from real requests; load generators must label synthetic traffic.

## Incident control and recovery

The application stores runs and exposes authorized exercise actions; it never gets general Docker control. A local operator CLI, to be implemented, resolves fixed adapter IDs against project-owned services. Its first mode is dry-run: report intended project labels, targets, configuration diff, TTL and inverse operation. It must reject targets outside `project-resolve` and arbitrary commands/paths.

Each adapter uses reversible configuration or a dedicated local fault proxy. Packet-level loss/routing scenarios, if implemented with NET_ADMIN, are confined to a dedicated network namespace, require explicit operator authorization and are absent from the default profile. Never grant privileged mode or host networking. Application-level delays must not be labeled measured packet loss.

One active exercise per lab initially. Before injection: pass baseline, save known-good config, acquire a lock, persist run ID and recovery journal, then apply. A maximum 30-minute fault lease triggers recovery through the operator runner; its crash/startup path checks the journal before allowing another run. No background guarantee is claimed until tested. Provide an independently executable recovery command for a crashed application/runner.

Normal reset restores configuration, removes only run-specific faults/fixtures, restarts only changed project services, then runs readiness, isolation and business-transaction checks. Preserve evidence and mark interrupted runs aborted. Full reseed is a distinct destructive-to-lab-data action requiring explicit confirmation and backup/export first; never use system-wide prune or wildcard deletion. Test recovery after partial injection, API failure and runner termination.

Track `queued → injecting → active → validating → resolved` with `failed`, `aborted` and `recovery_required` paths. Start the resolution clock only when the expected fault is verified. Use server timestamps and monotonic elapsed measurement while running; after restart, preserve wall-clock provenance and flag clock uncertainty. Stop only after validation passes. Record hints used, evidence hashes, RCA and competency review; never equate a button click or reset with resolution.

## Resource and release gates

Proposed profiles: core, identity, observability and exercises. Start only the phase's required services. Initial planning allowance: 4 GiB core, 2 GiB identity and 4 GiB observability/exercises, 4 logical CPUs aggregate target, 20 GiB working disk. These are budgets to validate, not measurements or enforced limits yet. Set per-service limits in Compose and measure startup and steady state. Keep at least 8 GiB host headroom and do not stop other projects to make room. No GPU or model runtime is required.

Before deployment: resolve exact dependency/image pins, verify internal-network connectivity and issuer routing, generate local secrets, confirm port availability and Docker resource allocation, implement startup/reset checks, and review the design. [Dependency policy](DEPENDENCIES.md) defines the pinning gate. [STATE.md](../STATE.md) owns host observations and unresolved checks.


Organization configuration extension: migration 002 adds pre-provisioned tenant profiles under FORCE RLS. Versioned GET/PUT and transactional audit writes support the [customer configuration workflow](ORGANIZATION_GUIDE.md). This completes the initial configuration slice; individual accounts, enterprise membership and onboarding remain Phase 2.

## Phase 2 design proposal

The [identity design](superpowers/specs/2026-12-01-identity-design.md) details 2A local TLS/OIDC/roles, followed by 2B onboarding and 2C SAML federation. It is pending review, not implementation evidence. STATE.md remains the source of delivery status.

## Local Kubernetes deployment target

The [Kubernetes track](KUBERNETES_TRACK.md) adds a proposed dedicated kind cluster alongside Compose, reusing application images with a separate synthetic dataset. Map stateless services to Deployments/Services, database storage to StatefulSet/PVC and migrations to a Job. Use project-local kubeconfig and explicit cluster identity guards; published interfaces remain loopback-only. CNI policy enforcement, gateway routing, state persistence and reset require real acceptance tests. Kubernetes is planned, not currently deployed; detailed target-specific identity/TLS configuration precedes implementation.
