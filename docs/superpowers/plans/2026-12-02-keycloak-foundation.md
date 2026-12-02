# Keycloak foundation implementation plan

> Execute inline using executing-plans and test-driven-development; fresh review before delivery. Full-auto implementation is authorized.

**Goal:** Run a pinned, privately networked Keycloak with a separate database, repeatable realm/client provisioning and real discovery verification, preserving existing application data and TLS material.
**Architecture:** Optional identity overlay adds identity-data network to existing PostgreSQL, Keycloak and an ephemeral operator. Operator has no ports/socket; secrets are in a new ignored protected directory, existing .env is unchanged. Gateway routing, application JWT/memberships and frontend PKCE remain the subsequent integration increment.
**Tech Stack:** Keycloak 26.8.2, existing PostgreSQL 18.7, Python stdlib plus existing container psycopg.
**Spec:** ../specs/2026-12-01-identity-design.md

## Constraints and review focus

No host trust/network changes, existing secret/cert overwrite, volume removal or authentication cutover. Explicit local Docker and project scope. No secret output/argv. Dry runs precede effects. Existing databases/roles must be checked before adoption; partial credentials refused. Administrative endpoints remain unproxied. Provisioning preserves existing realm and credentials, reports conflicts rather than silently relaxing controls. Failed setup leaves reusable data and a clear retry path.

## Task 1: protected setup and deployment

- [x] Write failing tests in scripts/test_identity.py for dry-run/no secrets/processes, existing and partial secret preservation, path rejection, safe Compose endpoint, no host ports, private networks and immutable image pin.
- [x] Implement scripts/identity.py and compose.identity.yaml. Fixed actions setup/preflight/start/provision/verify; no destructive action. New credentials live under secrets/identity/runtime.env, owner-protected creation; no edits to existing .env.
- [x] Add infra/identity_operator.py: database provisioning only creates missing fixed role/database; existing ownership must match; password is never rotated on retry. Existing role connection must validate before adoption. Use separate fixed keycloak database and identity role. Capture a protected application backup before topology change; verify restore in a disposable test database before claiming recoverability.
- [x] Run scripts suite green, dry runs, capability checks, start local service after reviewed configuration. Preserve core data and certificates.

## Task 2: realm and client

- [x] Test realm/client settings before implementation: resolve realm, 120 second tokens, refresh rotation/reuse 0, no registration, public resolve-web client with PKCE S256, exact redirect/logout/origin, code-only flow and resolve-api audience mapper.
- [x] Provision through ephemeral internal operator using admin credentials only there; no master/admin HTTP proxy. Retry creates missing objects only, validates existing contract and refuses drift. No user password grant for application login.
- [x] Verify real discovery issuer and JWKS, client policy and repeated provisioning. Record limitations: API remains bootstrap, synthetic identities/memberships and browser sign-in are subsequent work.

## Task 3: delivery

- [x] Run full scripts and relevant application suite, real TLS/core readiness and identity verification; document exact output and troubleshooting.
- [x] Update operations/security/test/dependency/verification docs and state; capture a sanitized real report; fresh review; secret-scan exact staged content, sequential commit/push and remote hash verification.

## Rulings

STATE.md remains the only state/coordination ledger. Existing feature branch and project directory preserve live mounts. This increment establishes the private identity service; it does not claim full Phase 2A, PKCE browser login, membership enforcement or installed browser trust.

## Execution evidence

Implemented and verified 2026-12-02. STATE.md and docs/VERIFICATION.md own exact results and Git delivery. Fresh review identified inherited role adoption; added rejection with red/green regression and re-provisioned successfully. Restore drill verifies three application table counts only; identity restore and complete policy verification remain pending.
