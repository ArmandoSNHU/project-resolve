# Changelog

Repository changes, not deployment claims. Current state and verification belong in [STATE.md](STATE.md).

## Unreleased

### Added

- Private Keycloak 26.8.2 foundation with separate database, protected credentials, repeatable PKCE client provisioning, application backup/restore count drill and restart checks. Application authentication remains bootstrap pending integration.

- Optional local TLS gateway, protected non-replacing certificate tooling, 13 TLS regression tests, real positive/negative handshakes and recovery evidence. Host trust and Keycloak remain separate work.

- Local Postman CLI 1.96.0 runner, 14 API assertions, 11 runner tests, safe report filtering and reviewed verification evidence.

- Persisted tenant organization configuration, optimistic version conflicts, transactional audit writes, ticket severity defaults and an accessible demo/live configuration screen.
- Migration 002, configuration acceptance guide/Postman requests and regression coverage for tenant/RLS boundaries, audit rollback and mode-switch feedback.

- Optional non-root Linux tools profile, fixed-target Bash diagnostics, disposable permission recovery, ten behavioral test methods and Linux operations/troubleshooting documentation.

- Layer-by-layer operations runbook, test-to-control matrix and security baseline with explicit monitoring/coverage gaps and read-only runtime evidence.

- Runnable Phase 1 ticket workflow with tenant-bound bootstrap credentials, PostgreSQL row-level security, audit writes and real Redis/database readiness checks.
- React operations dashboard, demo/live separation, ticket creation/status/search, topology view, planned training view and Pages base-path build.
- Pinned Compose/Docker builds, isolated database tests, safe project-scoped lifecycle helpers, readiness probes, live persistence smoke test and Postman collection.
- Regression coverage for cross-tenant access, credential destinations, accessible dialogs, mutation-refresh failures, project-name overrides and sanitized gateway logs.

- Ongoing screenshot evidence requirements for visible milestones and incident diagnosis/recovery, with safe storage and provenance rules.

- GitHub Pages dashboard delivery requirement, with early static-build support and explicit demo/live boundaries while keeping backend services private.

- Requirements and agent instructions for the Project Resolve enterprise SaaS homelab.
- Phase 0 architecture proposal with topology, identity/tenant boundaries, local integration design, observability and incident recovery.
- Delivery roadmap with measurable phase gates and dependency pinning requirements.
- Twenty learner exercise specifications and separate instructor injection/validation designs.
- Engineering competency matrix and synthetic customer discovery, implementation, RCA and portfolio templates.
- README, ignored local-secret/runtime paths and an empty-secret `.env.example` contract.

### Not yet implemented

- Enterprise authentication/onboarding, telemetry, webhook workers, fault adapters and CI.
- Later-phase dependency/image pins and their compatibility validation.
- Completed exercises, measured performance results and customer case studies.

### Kubernetes scope addition

- Added the requested local Kubernetes build/troubleshooting track, K0-K4 acceptance gates and ten proposed competency exercises. Recorded read-only environment findings and version-compatibility requirements. No cluster/tool installation or application changes.


## 2026-12-02 identity integration increment

Added HTTPS realm gateway, preserved synthetic identity fixtures, JWT/membership/role enforcement and PKCE frontend code. Deployed with bootstrap authentication retained; trusted browser acceptance and OIDC cutover remain pending. Verification: 58 backend, 18 frontend, 44 scripts, 10 Linux tests. See [current state](STATE.md), [identity guide](docs/KEYCLOAK.md) and [verification](docs/VERIFICATION.md).
