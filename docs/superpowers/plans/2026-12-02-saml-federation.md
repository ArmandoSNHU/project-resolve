# SAML Federation Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans; TDD and explicit scoped dry-runs.

**Goal:** Real signed local enterprise federation with mismatch recovery.
**Architecture:** Second private Keycloak, imported synthetic realm, fixed signed client and resolve broker; application membership remains server-managed.
**Tech Stack:** Existing pinned Keycloak26.8.2/PostgreSQL/NGINX and Python.
**Spec:** docs/superpowers/specs/2026-12-02-saml-federation.md

## Constraints
Preserve original credentials/certificates/keys/data. No host ports for IdP, paid/cloud/model calls, external destinations or bootstrap administrator. No public signup or implicit application memberships. Default dry-run.

## Review focus
Wrong issuer/ACS, disabled signature validation, accidental existing-user linking, seed overwrite after restart, incomplete certificate-reset recovery, private admin routes exposed, assertions in logs.

### Task1: Foundation
- [x] Failing setup/metadata tests before implementation; stable protected credentials and seed.
- [x] Separate database owner/role, no admin; internal-only service using existing pinned image.
- [x] Real start, metadata, repeat/start persistence and backup/restore; inspect network/ports/credentials by aggregate only.
- [x] Docs, exact tests, staged review, commit/push (foundation d3870da).

### Task2: Broker and gateway
- [x] Failing config/route/isolation/reset tests; signed exact broker and passwordless linked fixture with Cedar-only membership.
- [x] Gateway fixed allowlists with lazy fixed upstream resolution for optional IdP, no assertion/query logging. Bootstrap recovery unchanged.
- [x] Real browser federation + tenant denial, bad certificate failure/reset, repeat login/logout; capture safe screenshots.
- [ ] Full relevant suites, docs and commit/push.

Ruling: share existing private identity-data network, but isolate process, realm and DB credentials. This avoids recreating retained PostgreSQL solely to attach a network; network peers remain a trust boundary. Optional federation service lifecycle stays explicit in federation.py; lazy fixed gateway resolution avoids breaking regular OIDC when fixture is stopped. No new auth_mode overlay selection needed. Initial seed import skips existing realms and never updates them; future configuration changes must be separately designed, not achieved by deleting databases.

Current ledger: scripts98green; initial/repeated start, backup/restore, restart certificate/file preservation and no app table access verified. Independent reviewer unavailable; local review limitation remains explicit.

Integration ledger: scripts107green, real signed login/isolation/mismatch/reset/logout verified; one-time temporary-admin logout repair retired its client. Final review/docs/push follows.
