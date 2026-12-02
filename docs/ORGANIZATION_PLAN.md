# Organization configuration implementation plan

Continue the approved Phase 1 accounts/configuration scope. Implement inline with test-first development; use the existing working branch inside the project.

## Design

Two pre-provisioned synthetic organizations have an ID, token-bound tenant ID, display name, reporting timezone (UTC, America/Chicago or Europe/London), default ticket severity and version. GET/PUT `/api/v1/organization` operates only on the authenticated tenant. PUT requires the last-read version and all editable fields; stale writes return 409. No tenant selector, organization creation, credentials, notification delivery or membership editing is exposed.

Database migration 002 seeds profiles without overwriting edits, applies FORCE RLS and grants SELECT/UPDATE only to the runtime role. Updates and audit events share a transaction. Missing ticket severity uses the organization's default. `/me` returns its persisted display name. The existing migration lock serializes schema changes; numbered migrations are applied once using the ledger.

The dashboard adds an Organization section with explicit demo/session-only versus live/persisted labeling. It shows the current version, editable settings and saved/error feedback. Failed writes retain the draft; conflicts require a refresh. No customer metrics or onboarding completion is inferred from settings.

## Verification sequence

- [x] Baseline core/safety/Linux tests.
- [x] Failing backend tests for auth, isolation, validation, conflicts, persistence, RLS and audit atomicity; implement schema/store/routes.
- [x] Failing frontend tests for demo configuration, live save and rejected save; implement view and client methods.
- [x] Full suites, rebuild/restart changed services, apply migration and validate live persistence/isolation without losing current data.
- [x] Capture screenshot, update API/Postman/operations/security/test docs and troubleshooting record.
- [ ] Sensitive-content review, commit and sequential push; update handoff.
