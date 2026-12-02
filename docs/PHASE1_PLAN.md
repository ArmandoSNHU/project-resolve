# Phase 1 implementation plan

Goal: a real tenant-scoped ticket workflow, a Pages-compatible operations dashboard, and a reproducible local Compose deployment. Execute inline with test-first backend behavior and a final independent review. Spec: PROJECT_SPEC.md and docs/ARCHITECTURE.md.

## Constraints and decisions

- Work in this project on a feature branch; preserve the uncommitted documentation handoff. STATE.md remains the sole progress ledger.
- Phase 1 authentication uses explicitly enabled local bootstrap bearer credentials bound to a server-side tenant. No default credentials or unauthenticated tenant header. Keycloak replaces bootstrap in Phase 2.
- PostgreSQL row-level security with a non-owner runtime role; migration runs with a separate admin connection. Redis readiness is real. No SQLite substitute for integration verification.
- Dashboard defaults to labeled demo mode; live connection requires an operator token kept only in memory. No guessed health/latency values. Pages mode uses a configurable base path and hash navigation.
- Exact package versions from PyPI/npm; lock transitive dependencies. Resolve container tags and digests before deployment. No model/cloud runtime.
- Computer-use node_repl capability was not listed in available tools at initial discovery; recheck before capture and report the actual limitation if it remains unavailable.

## Tasks and validation

- [x] Backend: `backend/resolve/{app,store,config}.py`, migration SQL and pytest suite. Test missing/bad credentials (401), header spoofing (no cross-tenant access), cross-tenant GET/PATCH (404), persistence, validation (422), configuration fail-closed, DB/RLS enforcement and health dependency failures. Watch failure before implementation. Endpoints: live/ready, me, services, ticket list/create/get/update.
- [x] Frontend: `frontend/src/{App,api,styles}`. React/TypeScript operations console with overview, service topology, tenant-scoped ticket list/detail/create/update, search, demo/live switch and honest planned areas. Test demo labeling, ticket filtering/creation, live error handling without fallback, and base-path build. Build with npm lockfile.
- [x] Deployment: Compose project `project-resolve`, PostgreSQL/Redis/API/NGINX, pinned tags+digests, internal data network, only loopback port 8088 published. Startup script creates random local secrets without printing; dry-run preflight checks ports and config. Smoke test creates a ticket and verifies persistence across API restart. Recovery restarts project services without removing data.
- [x] Documentation: real API inventory plus docs-as-contract test; local commands, pin inventory, actual test results and limitations; Postman collection for Phase 1 endpoints.
- [x] Validate full backend/frontend suites and live Compose workflow. Review code. Capture screenshot via computer use if runtime exists; otherwise record capture blocked, with browser-render fallback evidence explicitly labeled by method if available. Update STATE.md with exact results and restart point. Historical push restriction superseded by current AGENTS.md: verified feature-branch pushes are authorized; public deployment remains separate.

## Review focus

Tenant credential/header mismatch; pooled/session tenant state; secrets in assets/logs; dependency failures and stale UI; unsafe reset targeting unrelated Docker resources. Each must be covered by the owning task's tests or explicit live inspection.
