# Delivery roadmap

This is the planned delivery sequence. [STATE.md](STATE.md) owns current progress. Tests and documentation evolve in every phase; Phase 8 is the final audit, not the first security review.

| Phase | Deliverables | Exit evidence |
|---|---|---|
| 0 — inspect/design | Environment report, requirements, architecture/topology, safety boundaries, 20 exercise designs, roadmap and portfolio matrix | Documents consistent; design reviewed; unknowns explicitly recorded; no unverified operational claims |
| 1 — core/deployment | React shell; FastAPI tenant-scoped accounts/configuration/tickets; PostgreSQL migrations; Redis; NGINX; Compose; health/readiness; synthetic seed; `.env` validation | Exact dependency/image pins; clean build; real DB persistence across restart; two-tenant isolation tests; localhost-only published ports; startup/reset smoke tests |
| 2 — identity/onboarding | Keycloak OIDC authorization code + PKCE; role/membership mapping; onboarding wizard; audit log; federation fixture for SAML | Login/logout/token expiry and role-denial tests; stable issuer from browser and containers; two synthetic organizations accepted; no tenant chosen solely from request headers |
| 3 — integrations | Versioned REST contract; API keys; durable outbox/worker; HMAC webhooks; retries/dead letters; local receiver; Postman collection | Duplicate requests/events handled idempotently; retry recovery verified; signature/replay tests; destination allowlist; collection passes against real services |
| 4 — diagnostics | PowerShell/Bash probes; DNS/TCP/TLS/HTTP tools; isolated network fault targets | Probes produce structured timestamps/exit codes; blocked arbitrary destinations and command injection; same diagnosis from both shells; no host changes |
| 5 — observability | Prometheus metrics; Grafana dashboards; Loki logs; OTel collector and local trace backend; alerts | One real request correlated across proxy/API/DB/worker/receiver; deliberate failure appears in telemetry; retention/resource bounds exercised; secrets redacted |
| 6 — support/simulator | Ticket lifecycle; learner/instructor separation; 20 fault adapters; timers/evidence; reset; RCA workflow | Every fault has baseline → injection failure → repair pass → reset pass evidence; dry-run containment tests; restart recovery; no completed record without validation |
| 7 — solutions training | Discovery/architecture/onboarding/POC scenarios; SAML federation exercise; acceptance and handoff packs | Three end-to-end synthetic customer implementations accepted against written criteria; integration demo reproducible; support handoff complete |
| 8 — release/portfolio | CI, security/secret/dependency checks; accessibility and browser tests; runbooks; sanitized case studies; demo walkthrough | Clean-checkout run; backup restore and recovery drill; all suites pass with exact results; each competency claim links to evidence; remaining limitations documented |

## Phase 1 work order

Cross-phase dashboard requirement: Phase 1 establishes a static-buildable React shell, configurable API client, project-site base path and separate demo/live data sources. Phases 2–6 populate it with real workflows and explicit connection states. Phase 8 validates the GitHub Pages artifact, subpath navigation/refresh, accessibility, disconnected behavior, absence of secrets/solutions in the bundle and the approved private-lab connection strategy. Publishing requires separate authorization.

1. Resolve resource and dependency selection gates in [architecture](docs/ARCHITECTURE.md) and [dependency policy](docs/DEPENDENCIES.md).
2. Write failing tenant-isolation, configuration, migration and readiness tests before implementing their behavior.
3. Build the smallest real vertical slice: synthetic organization → authenticated/isolated request contract → persisted ticket → React view. Until Keycloak lands, use test identities only in tests and a clearly disabled-by-default local bootstrap flow; never silently ship an authentication bypass.
4. Add reproducible Compose startup with a fixed project name, health checks, non-root runtime users where supported, named project volumes, and verified localhost bindings.
5. Verify restart persistence, document exact commands, and capture actual build/test outputs. Do not start later phases by substituting fake operational metrics.

## Definition of an implemented exercise

Screenshot evidence is a cross-phase deliverable: capture verified visible milestones as they are built, and before/during/after incident states where applicable. Follow `docs/PORTFOLIO.md` for metadata and redaction. Phase handoffs must list captures or explain missing evidence; Phase 8 curates existing captures rather than reconstructing the entire history.

The learner ticket, private fault adapter, validation, recovery and hints share a stable ID. Run against real project services. Save adapter version, run ID, start/end timestamps, evidence, repair action, validation result and reset result. Failed or incomplete runs remain visible but confer no competency credit.

## Phase 2 design proposal

The [identity design](docs/superpowers/specs/2026-12-01-identity-design.md) details 2A local TLS/OIDC/roles, followed by 2B onboarding and 2C SAML federation. It defines the identity design; full-auto execution is authorized. STATE.md remains the source of delivery status and verified evidence.

## Kubernetes delivery track

Kubernetes is an added user requirement. Follow [K0-K4](docs/KUBERNETES_TRACK.md): dedicated local cluster foundation; real application deployment; operational/security checks; identity/routing/telemetry parity; scheduling and Helm/CI delivery. The recommended sequence starts after the first Compose identity slice, then grows alongside Phases 4-8. Compose remains the reference deployment. Cluster installation/manifests alone do not satisfy acceptance or competency credit.
