# Operator provisioning — storage prerequisites

2026-12-02: attempting a real third synthetic tenant failed because organizations_tenant_id_check and tickets_tenant_id_check only allowed northstar/cedar. New real PostgreSQL/API tests produced `2 failed, 71 passed, 1 warning in 8.01s`. These were expected test-first failures, not a live customer outage.

Migration005 replaces the organization fixed-name check with a bounded lowercase slug and ticket fixed-name check with a foreign key to organizations. Existing rows, forced RLS policies and application grants remain. Unknown ticket tenants must fail with ForeignKeyViolation; application credentials still cannot insert organizations. Actual third-tenant ticket/API/onboarding access and Northstar denial are tested in resolve_test only; fixtures are cleaned by exact tenant ID. No new live organization or user is created by this migration.

Final suite and retained-database migration evidence are recorded in VERIFICATION. Operator provisioning and new-customer browser acceptance follow separately.

Live migration dry-run initially failed with Compose's `interactive run is not supported in dry-run mode`; disabling stdin/TTY did not change it. The detached dry-run (`--dry-run run -d ... migrate`) previews the same migration container without launching it; actual execution remains attached for exit-status verification. No broad orphan cleanup: the optional federation container is intentionally absent from the base OIDC overlay.

## Audited provisioning implementation

Missing resolve.provisioning module failed test collection before implementation. Added protected operator_provisioning ledger, immutable request fingerprint and issuer/subject binding, atomic organization/membership/two-audit creation, idempotent retries that preserve later customer edits, drift/unmanaged-record refusal and audited membership toggles. Real DB audit-failure injection rolls back creation. Password manifest setup is stable; simulated database failure after identity creation proves retry creates the user only once and does not reset credentials.

First live operator run failed before any identity/database mutation: the Python script under /operator could not import resolve from /app. Aggregate reproduction returned exit1/resolve_module_missing true. Uvicorn and test module execution had included their working directory, masking this entrypoint difference. Explicit operator-only PYTHONPATH=/app corrects it; no app API/auth configuration changed. Final live acceptance is recorded in VERIFICATION.
